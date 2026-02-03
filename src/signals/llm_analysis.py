import logging
import json
import os
import requests
import re
import time
from string import Template
from abc import ABC, abstractmethod
import anthropic
from google import genai
from google.genai import types
from src.config.manager import ConfigManager
from src.utils.decorators import retry_with_backoff
from src.database.manager import save_neural_memory, get_recent_neural_memories, get_latest_neural_memory

logger = logging.getLogger(__name__)

MOCK_FILE = "data/llm_mock_response.json"

class LLMProvider(ABC):
    """
    Abstract base class for LLM providers.
    """
    @abstractmethod
    def generate(self, prompt: str) -> dict:
        """
        Sends a prompt to the LLM and returns a parsed dictionary response.
        """
        pass

class OllamaProvider(LLMProvider):
    def __init__(self, base_url: str, model: str):
        self.base_url = base_url
        self.model = model

    @retry_with_backoff(retries=2, backoff_in_seconds=1)
    def _send_request(self, payload: dict) -> dict:
        response = requests.post(self.base_url, json=payload, timeout=120)
        response.raise_for_status()
        return response.json()

    def generate(self, prompt: str, expect_json: bool = True) -> dict:
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False
            }
            if expect_json:
                payload["format"] = "json"

            result = self._send_request(payload)
            raw_response = result.get("response", "")

            if not expect_json:
                return {"response": raw_response}

            # Intentar extraer bloque JSON si está envuelto en markdown
            json_match = re.search(r'```json\s*(.*?)\s*```', raw_response, re.DOTALL)
            cleaned_response = json_match.group(1) if json_match else raw_response.strip()
            
            try:
                return json.loads(cleaned_response)
            except json.JSONDecodeError:
                logger.warning(f"Ollama JSON Error. Raw: {raw_response[:100]}...")
                return {"decision": "NEUTRAL", "reasoning": raw_response, "confidence": 0}

        except requests.exceptions.RequestException as e:
            logger.warning(f"Ollama no disponible: {e}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Error decodificando respuesta JSON de Ollama: {e}")
            raise

class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model
        self.url = "https://api.openai.com/v1/chat/completions"

    @retry_with_backoff(retries=2, backoff_in_seconds=1)
    def generate(self, prompt: str) -> dict:
        if not self.api_key:
            raise ValueError("OpenAI API Key is missing.")

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        # Enforce JSON mode if supported by model, or rely on system prompt
        response_format = {"type": "json_object"} if "gpt" in self.model else None

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are a quantitative trading assistant. You must respond in valid JSON format."},
                {"role": "user", "content": prompt}
            ]
        }
        if response_format:
            payload["response_format"] = response_format

        try:
            response = requests.post(self.url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()

            result = response.json()
            content = result['choices'][0]['message']['content']

            # OpenAI usually returns clean JSON with json_object mode, but safety check
            json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
            if json_match:
                content = json_match.group(1)

            return json.loads(content)

        except requests.exceptions.RequestException as e:
            logger.warning(f"OpenAI API error: {e}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding OpenAI JSON response: {e}")
            raise

class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model
        if not self.api_key:
            raise ValueError("Anthropic API Key is missing.")
        self.client = anthropic.Anthropic(api_key=api_key)

    @retry_with_backoff(retries=2, backoff_in_seconds=1)
    def generate(self, prompt: str) -> dict:
        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            content = message.content[0].text

            # Extract JSON
            json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
            if json_match:
                content = json_match.group(1)
            else:
                 # Clean up potential markdown if no code block
                content = content.strip()
                if content.startswith('```') and content.endswith('```'):
                     content = content[3:-3].strip()
                     if content.startswith('json'):
                         content = content[4:].strip()

            return json.loads(content)

        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            raise

class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model
        if not self.api_key:
            raise ValueError("Gemini API Key is missing.")
        self.client = genai.Client(api_key=api_key)

    @retry_with_backoff(retries=2, backoff_in_seconds=1)
    def generate(self, prompt: str) -> dict:
        try:
            # Attempt to use JSON mode via generation config
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )
            content = response.text
            return json.loads(content)

        except Exception as e:
            logger.warning(f"Gemini API error (first attempt): {e}. Retrying with regex extraction.")
            # Fallback for models not supporting strict JSON mode or other issues
            try:
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt
                )
                content = response.text
                json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
                if json_match:
                    content = json_match.group(1)
                return json.loads(content)
            except Exception as e2:
                 logger.error(f"Gemini API error (final): {e2}")
                 raise


class LLMAnalyzer:
    """
    Cerebro Profundo: Uses an LLM to perform high-level reasoning over market data.
    Now supports multiple providers via the Singularity Protocol.
    """
    def __init__(self, model=None):
        self.config_manager = ConfigManager()
        self.providers_cache = {}

        llm_config = self.config_manager.get_llm_config()

        # Determine provider
        self.provider_type = llm_config.get("provider", "ollama")

        # Determine model (argument overrides config for backward compatibility, though config is preferred)
        config_model = llm_config.get("model", "llama3")
        self.model = model if model else config_model

        # Determine reasoning mode (simple vs agentic)
        self.reasoning_mode = llm_config.get("reasoning_mode", "simple")

        self.provider = self._initialize_provider(self.provider_type, self.model, llm_config)
        self.neural_link_path = "NEURAL_LINK.md"
        logger.info(f"LLMAnalyzer initialized with provider: {self.provider_type}, model: {self.model}, mode: {self.reasoning_mode}")

    def save_thought(self, content: str, source: str = "NEURAL_LINK", is_pinned: bool = False):
        """
        Persists a specific thought or instruction to the Neural Memory.
        """
        db_path = self.config_manager.get_database_path()
        try:
            save_neural_memory(content, source=source, is_pinned=is_pinned, db_file=db_path)
            logger.info(f"🧠 Neural Link: Thought saved (Pinned={is_pinned})")
        except Exception as e:
            logger.error(f"Error saving thought to Neural Link: {e}")

    def _get_neural_link_context(self) -> str:
        """
        Retrieves the Neural Link context from the database (Memory Stream).
        Includes both pinned "Core Memories" and the recent stream.
        """
        db_path = self.config_manager.get_database_path()

        try:
            # Retrieve the memory stream history (Pinned + Recent)
            # Logic handled in DB manager: returns sorted by timestamp ASC
            memories = get_recent_neural_memories(limit=5, db_file=db_path)

            if not memories:
                return "No human intuition provided yet."

            # Format the context for the LLM
            context_lines = []
            for mem in memories:
                ts = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(mem['timestamp']))
                prefix = "[PINNED] " if mem.get('is_pinned') else ""
                source_label = "USER" # Default
                if mem.get('source') == "NEURAL_LINK_BOT":
                    source_label = "TIBURON"

                context_lines.append(f"{prefix}[{ts}] {source_label}: {mem['content']}")

            return "\n\n".join(context_lines)

        except Exception as e:
            logger.warning(f"Failed to retrieve Neural Link context: {e}")
            return "Error reading human intuition."

    def _initialize_provider(self, provider_type: str, model: str, config: dict) -> LLMProvider:
        if provider_type == "openai":
            openai_config = config.get("openai", {})
            api_key = os.getenv("OPENAI_API_KEY") or openai_config.get("api_key")

            # Use specific config or fallback if model is the generic default
            target_model = model
            if target_model == "llama3":
                target_model = openai_config.get("model", "gpt-4o")

            return OpenAIProvider(api_key=api_key, model=target_model)

        elif provider_type == "anthropic":
            anthropic_config = config.get("anthropic", {})
            api_key = os.getenv("ANTHROPIC_API_KEY") or anthropic_config.get("api_key")

            target_model = model
            if target_model == "llama3":
                target_model = anthropic_config.get("model", "claude-3-opus-20240229")

            return AnthropicProvider(api_key=api_key, model=target_model)

        elif provider_type == "gemini":
            gemini_config = config.get("gemini", {})
            api_key = os.getenv("GEMINI_API_KEY") or gemini_config.get("api_key")

            target_model = model
            if target_model == "llama3":
                target_model = gemini_config.get("model", "gemini-1.5-pro-latest")

            return GeminiProvider(api_key=api_key, model=target_model)

        elif provider_type == "ollama":
            ollama_config = config.get("ollama", {})
            base_url = ollama_config.get("base_url", "http://localhost:11434/api/generate")
            return OllamaProvider(base_url=base_url, model=model)

        else:
            logger.warning(f"Unknown provider '{provider_type}'. Fallback to Ollama.")
            return OllamaProvider(base_url="http://localhost:11434/api/generate", model=model)

    def _get_provider_for_role(self, role: str) -> LLMProvider:
        llm_config = self.config_manager.get_llm_config()
        agent_roles = llm_config.get("agent_roles", {})

        if role in agent_roles:
            role_config = agent_roles[role]
            provider_type = role_config.get("provider", self.provider_type)
            model = role_config.get("model", self.model)

            cache_key = f"{provider_type}:{model}"
            if cache_key in self.providers_cache:
                return self.providers_cache[cache_key]

            try:
                provider = self._initialize_provider(provider_type, model, llm_config)
                self.providers_cache[cache_key] = provider
                logger.info(f"Initialized specific provider for role '{role}': {provider_type}/{model}")
                return provider
            except Exception as e:
                logger.error(f"Failed to initialize specific provider for role {role}: {e}. Falling back to default.")
                return self.provider

        return self.provider

    def _generate_risk_analysis_prompt(self, context_data: dict) -> str:
        """
        Agent 1: Risk Manager (Adaptive).
        Focuses on risks, with style adapted by optimizer (Paranoid vs Rational).
        """
        regime = context_data.get('regime')
        optimized_params = self.config_manager.get_optimized_parameters(regime) if regime else {}
        style = optimized_params.get("risk_analyst_style", "paranoid")

        prompt_key = f"risk_analyst_{style}"
        template_str = self.config_manager.get_prompt(prompt_key)

        if not template_str:
            logger.warning(f"Prompt key '{prompt_key}' not found. Falling back to default 'risk_analyst'.")
            template_str = self.config_manager.get_prompt("risk_analyst")

        params = {
            'asset': context_data.get('asset', 'el activo'),
            'regime': context_data.get('regime', 'Desconocido'),
            'price': context_data.get('price', 'N/A'),
            'technical_signal': context_data.get('technical_signal', 0),
            'sentiment_score': context_data.get('sentiment_score', 0.0),
            'frenzy_mode': context_data.get('frenzy_mode', False),
            'funding_rate': context_data.get('funding_rate', 'N/A'),
            'onchain_signal': context_data.get('onchain_signal', 'Neutral'),
            'news_headlines': context_data.get('news_headlines', 'Sin noticias'),
            'user_vibes': self._get_neural_link_context()
        }
        return Template(template_str).safe_substitute(params)

    def _generate_opportunity_analysis_prompt(self, context_data: dict) -> str:
        """
        Agent 2: Growth Analyst (Adaptive).
        Focuses on upside potential, with style adapted by optimizer (Aggressive vs Sustainable).
        """
        regime = context_data.get('regime')
        optimized_params = self.config_manager.get_optimized_parameters(regime) if regime else {}
        style = optimized_params.get("growth_analyst_style", "aggressive")

        prompt_key = f"growth_analyst_{style}"
        template_str = self.config_manager.get_prompt(prompt_key)

        if not template_str:
            logger.warning(f"Prompt key '{prompt_key}' not found. Falling back to default 'growth_analyst'.")
            template_str = self.config_manager.get_prompt("growth_analyst")

        params = {
            'asset': context_data.get('asset', 'el activo'),
            'regime': context_data.get('regime', 'Desconocido'),
            'price': context_data.get('price', 'N/A'),
            'technical_signal': context_data.get('technical_signal', 0),
            'sentiment_score': context_data.get('sentiment_score', 0.0),
            'vision_patterns': context_data.get('vision_patterns', 'Ninguno'),
            'onchain_signal': context_data.get('onchain_signal', 'Neutral'),
            'news_headlines': context_data.get('news_headlines', 'Sin noticias'),
            'user_vibes': self._get_neural_link_context()
        }
        return Template(template_str).safe_substitute(params)

    def _generate_synthesis_prompt(self, risk_analysis: dict, opportunity_analysis: dict, context_data: dict) -> str:
        """
        Agent 3: Portfolio Manager (The Decider).
        Synthesizes the views of Risk and Growth agents to make a final decision.
        """
        template_str = self.config_manager.get_prompt("portfolio_manager")
        params = {
            'asset': context_data.get('asset', 'el activo'),
            'risk_analysis': json.dumps(risk_analysis, ensure_ascii=False),
            'opportunity_analysis': json.dumps(opportunity_analysis, ensure_ascii=False),
            'price': context_data.get('price', 'N/A'),
            'regime': context_data.get('regime', 'Desconocido'),
            'user_vibes': self._get_neural_link_context()
        }
        return Template(template_str).safe_substitute(params)

    def _generate_prompt(self, context_data: dict) -> str:
        """
        Creates a detailed prompt for the LLM based on current market context.
        """
        template_str = self.config_manager.get_prompt("simple_analyst")
        params = {
            'asset': context_data.get('asset', 'el activo'),
            'regime': context_data.get('regime', 'Desconocido'),
            'price': context_data.get('price', 'N/A'),
            'technical_signal': context_data.get('technical_signal', 0),
            'sentiment_score': context_data.get('sentiment_score', 0.0),
            'frenzy_mode': context_data.get('frenzy_mode', False),
            'funding_rate': context_data.get('funding_rate', 'N/A'),
            'open_interest': context_data.get('open_interest', 'N/A'),
            'onchain_signal': context_data.get('onchain_signal', 'Neutral'),
            'vision_patterns': context_data.get('vision_patterns', 'Ninguno'),
            'news_headlines': context_data.get('news_headlines', 'No hay noticias recientes'),
            'user_vibes': self._get_neural_link_context()
        }
        return Template(template_str).safe_substitute(params)

    def _generate_position_management_prompt(self, context_data: dict) -> str:
        """
        Prompt for managing existing positions (DCA, Hold, Close).
        """
        template_str = self.config_manager.get_prompt("position_manager")
        if not template_str:
            template_str = """
            You are a Position Manager for a crypto trading bot.
            Current Position: $current_position (Entry: $entry_price, Size: $position_size, PnL: $pnl_pct%)
            Current Market Price: $current_price
            
            Technical Signal: $technical_signal
            Sentiment Score: $sentiment_score
            Market Regime: $regime
            User Intuition: $user_vibes

            Decide on the best course of action:
            - INCREASE: Add to position (DCA) if conviction is high and price is favorable.
            - HOLD: Maintain current position.
            - REDUCE: Sell a portion to lock profits or reduce risk.
            - CLOSE: Close the entire position immediately.

            Respond in JSON:
            {
                "decision": "INCREASE" | "HOLD" | "REDUCE" | "CLOSE",
                "quantity_modifier": float (0.0 to 1.0, e.g., 0.5 to increase by 50% or close 50%),
                "reasoning": "brief explanation"
            }
            """
        
        params = {
            'current_position': context_data.get('side', 'LONG'),
            'entry_price': context_data.get('entry_price', 0),
            'position_size': context_data.get('position_size', 0),
            'pnl_pct': context_data.get('pnl_pct', 0),
            'current_price': context_data.get('current_price', 0),
            'technical_signal': context_data.get('technical_signal', 0),
            'sentiment_score': context_data.get('sentiment_score', 0),
            'regime': context_data.get('regime', 'Unknown'),
            'user_vibes': self._get_neural_link_context()
        }
        return Template(template_str).safe_substitute(params)

    def analyze_position_management(self, context_data: dict) -> dict:
        """
        Asks the LLM how to manage an existing position.
        """
        prompt = self._generate_position_management_prompt(context_data)
        return self._call_llm(prompt)

    def analyze_sentiment(self, asset: str, headlines: list) -> dict:
        """
        Analiza un conjunto de titulares de noticias y devuelve un sentimiento y razonamiento.
        """
        template_str = self.config_manager.get_prompt("sentiment_analyst")
        params = {
            'asset': asset,
            'headlines': "\n- ".join(headlines)
        }
        prompt = Template(template_str).safe_substitute(params)
        return self._call_llm(prompt)

    def generate_neural_response(self, user_message: str, context_summary: str = "") -> str:
        """
        Generates a direct response to a user message in NEURAL_LINK.md.
        """
        template_str = self.config_manager.get_prompt("neural_chat")
        if not template_str:
            logger.warning("Prompt 'neural_chat' not found. Using default.")
            template_str = "Responde como un sistema de trading avanzado: $user_message"

        params = {
            'user_message': user_message,
            'context_summary': context_summary
        }
        prompt = Template(template_str).safe_substitute(params)

        try:
            # Reusing _call_llm which returns a dict
            response_dict = self._call_llm(prompt)

            # Try to get 'response', fallback to 'reasoning' or 'decision' or raw dict
            return response_dict.get("response", str(response_dict))
        except Exception as e:
            logger.error(f"Error generating neural response: {e}")
            return "Error en la transmisión neural."

    def get_strategy_suggestions(self, regime: str) -> dict:
        """
        Asks the LLM for suggested parameter ranges for the genetic optimizer
        based on the specified market regime.
        """
        template_str = self.config_manager.get_prompt("strategy_advisor")
        if not template_str:
            logger.warning("Prompt 'strategy_advisor' not found.")
            return {}

        params = {
            'regime': regime
        }
        prompt = Template(template_str).safe_substitute(params)

        try:
            # We use the default provider (or a specific 'strategy_architect' role if we defined one)
            # For now, default is fine.
            logger.info(f"Asking Strategy Architect for suggestions in {regime} regime...")
            suggestions = self._call_llm(prompt)
            logger.info(f"Strategy Suggestions received: {suggestions}")
            return suggestions
        except Exception as e:
            logger.error(f"Error getting strategy suggestions: {e}")
            return {}

    def get_market_opinion(self, context_data: dict, trade_history: list = None) -> str:
        """
        Generates a 'Shark Vision' narrative report of the market.
        """
        template_str = """
        You are TIBURON-01, an elite autonomous trading system based on biological principles.
        
        CONTEXT:
        - Price: $price
        - Trend (SMA200): $regime
        - Technical Signal: $technical_signal
        - Sentiment Score: $sentiment_score
        - Liquidity/Microstructure: $microstructure_signal
        - Recent Trades: $history
        
        USER INTUITION (Neural Link): $user_vibes

        Task: Give me a direct, professional, yet slightly cynical market assessment. 
        Are we hunting (high conviction) or lurking (waiting)? 
        Why? Explain the conflict between the signals (e.g. if sentiment contradicts technicals).
        Keep it under 100 words. Be sharp.
        """
        
        history_str = "No recent trades."
        if trade_history:
            history_str = ", ".join([f"{t['decision']} ({t['outcome']})" for t in trade_history[:3]])

        params = {
            'history': history_str,
            'price': context_data.get('price', 'N/A'),
            'technical_signal': context_data.get('technical_signal', 0),
            'sentiment_score': context_data.get('sentiment_score', 0),
            'microstructure_signal': context_data.get('microstructure_signal', 0),
            'regime': context_data.get('regime', 'Unknown'),
            'user_vibes': self._get_neural_link_context()
        }
        
        prompt = Template(template_str).safe_substitute(params)
        
        # We expect a text response, not JSON here.
        res = self._call_llm(prompt, expect_json=False)
        
        return f"🦈 **SHARK VISION** 🦈\n\n{res.get('response', 'Sin señal clara.')}"

    def execute_reasoning_chain(self, context_data: dict) -> dict:
        """
        Executes a multi-agent reasoning chain (Risk -> Opportunity -> Synthesis).
        """
        trace = []
        try:
            # Step 1: Risk Analysis
            risk_provider = self._get_provider_for_role("risk_analyst")
            risk_prompt = self._generate_risk_analysis_prompt(context_data)

            start_time = time.time()
            risk_analysis = self._call_llm(risk_prompt, provider=risk_provider)
            duration_ms = int((time.time() - start_time) * 1000)

            trace.append({
                "role": "risk_analyst",
                "provider": risk_provider.__class__.__name__,
                "model": risk_provider.model,
                "output": risk_analysis,
                "execution_time_ms": duration_ms
            })
            logger.info(f"Agentic Risk Level: {risk_analysis.get('risk_level')}/10")

            # Step 2: Opportunity Analysis
            growth_provider = self._get_provider_for_role("growth_analyst")
            opp_prompt = self._generate_opportunity_analysis_prompt(context_data)

            start_time = time.time()
            opportunity_analysis = self._call_llm(opp_prompt, provider=growth_provider)
            duration_ms = int((time.time() - start_time) * 1000)

            trace.append({
                "role": "growth_analyst",
                "provider": growth_provider.__class__.__name__,
                "model": growth_provider.model,
                "output": opportunity_analysis,
                "execution_time_ms": duration_ms
            })
            logger.info(f"Agentic Opportunity Level: {opportunity_analysis.get('opportunity_level')}/10")

            # Step 3: Synthesis
            portfolio_provider = self._get_provider_for_role("portfolio_manager")
            synthesis_prompt = self._generate_synthesis_prompt(risk_analysis, opportunity_analysis, context_data)

            start_time = time.time()
            final_decision = self._call_llm(synthesis_prompt, provider=portfolio_provider)
            duration_ms = int((time.time() - start_time) * 1000)

            trace.append({
                "role": "portfolio_manager",
                "provider": portfolio_provider.__class__.__name__,
                "model": portfolio_provider.model,
                "output": final_decision,
                "execution_time_ms": duration_ms
            })

            logger.info(f"Agentic Final Decision: {final_decision.get('decision')} (Conf: {final_decision.get('confidence')})")

            final_decision['trace'] = trace
            return final_decision

        except Exception as e:
            logger.error(f"Error in Reasoning Chain execution: {e}", exc_info=True)
            # Fallback to simple mode if chain fails
            result = self._call_llm(self._generate_prompt(context_data))
            # Just return empty trace on failure fallback
            result['trace'] = []
            return result

    def get_llm_signal(self, context_data: dict) -> dict:
        """
        Sends the prompt to the LLM and parses the response.
        Supports 'simple' (one-shot) or 'agentic' (chain-of-thought) modes.
        """
        if self.reasoning_mode == "agentic":
            return self.execute_reasoning_chain(context_data)
        else:
            prompt = self._generate_prompt(context_data)

            start_time = time.time()
            result = self._call_llm(prompt)
            duration_ms = int((time.time() - start_time) * 1000)

            result['trace'] = [{
                "role": "simple_analyst",
                "provider": self.provider.__class__.__name__,
                "model": self.provider.model,
                "output": result.copy(),
                "execution_time_ms": duration_ms
            }]
            return result

    def get_deep_predator_reasoning(self, context_data: dict, trade_history: list = None) -> dict:
        """
        Final Level: Predator Reasoning.
        Analyzes the current moment PLUS the recent history to avoid flip-flopping.
        """
        template_str = self.config_manager.get_prompt("deep_predator")
        if not template_str:
            # Fallback inline prompt if not in prompts.json
            template_str = """
            You are an Institutional HFT Predator.
            RECENT HISTORY: $history
            CURRENT STATE:
            - Price: $price
            - Technicals: $technical_signal
            - Sentiment: $sentiment_score
            - Microstructure: $microstructure_signal
            - Market Regime: $regime
            
            USER INTUITION: $user_vibes

            Your goal is to maximize PnL and AVOID flip-flopping (frequent switching between LONG/SHORT).
            If a trade is open, decide if we should HOLD or CLOSE.
            If no trade is open, decide if we should ENTER or WAIT.

            Respond ONLY in valid JSON:
            {
                "decision": "LONG" | "SHORT" | "NEUTRAL" | "HOLD" | "CLOSE",
                "confidence": float (0-1),
                "reasoning": "string",
                "hft_emulation_note": "string"
            }
            """
        
        history_str = "No recent trades."
        if trade_history:
            history_str = "\n".join([f"- Trade {t['trade_id']}: {t['decision']} | PnL: {t['pnl_percent']}% | Reason: {t['market_regime']}" for t in trade_history])

        params = {
            'history': history_str,
            'price': context_data.get('price', 0),
            'technical_signal': context_data.get('technical_signal', 0),
            'sentiment_score': context_data.get('sentiment_score', 0),
            'microstructure_signal': context_data.get('microstructure_signal', 0),
            'regime': context_data.get('regime', 'Unknown'),
            'user_vibes': self._get_neural_link_context()
        }
        
        prompt = Template(template_str).safe_substitute(params)
        return self._call_llm(prompt)

    def repair_and_parse_json(self, raw_text: str) -> dict:
        """
        Attempts to clean and repair malformed JSON from LLMs.
        Handles missing commas, unescaped newlines, and surrounding prose.
        """
        if not raw_text:
            return {}

        try:
            # 1. Clean prose before/after JSON
            json_match = re.search(r'(\{.*\})', raw_text, re.DOTALL)
            if json_match:
                raw_text = json_match.group(1)

            # 2. Pre-repair: Remove trailing commas in lists/objects
            raw_text = re.sub(r',\s*([\]\}])', r'\1', raw_text)
            
            # 3. Handle missing commas between key-value pairs (common in local models)
            # Find instances of "key": "value" "next_key":
            raw_text = re.sub(r'("\s*:\s*[^,]*?)\s*("\s*[a-zA-Z0-9_]+\s*"\s*:)', r'\1,\2', raw_text)

            # 4. Handle unescaped newlines within strings
            # This is tricky, but we can replace newlines that aren't followed by a key
            # (Simplification: just try to load first)
            
            return json.loads(raw_text)

        except json.JSONDecodeError:
            # Last ditch effort: simple regex extraction for known keys
            logger.warning(f"JSON Repair failed. Attempting regex extraction. Raw: {raw_text[:50]}...")
            extracted = {}
            for key in ["decision", "confidence", "reasoning", "pattern", "signal", "score"]:
                val_match = re.search(f'"{key}"\\s*:\\s*"?(.*?)"?\\s*[,}}]', raw_text, re.IGNORECASE)
                if val_match:
                    extracted[key] = val_match.group(1).strip('"')
            return extracted if extracted else {}

    def _call_llm(self, prompt: str, provider: LLMProvider = None, expect_json: bool = True) -> dict:
        """
        Helper method to call the configured provider or use mock.
        """
        target_provider = provider if provider else self.provider

        # Primero intentamos usar el archivo mock si existe (para desarrollo/offline)
        if os.path.exists(MOCK_FILE):
            try:
                with open(MOCK_FILE, 'r') as f:
                    mock_data = json.load(f)
                    logger.info("Cerebro Profundo: Usando respuesta mock desde archivo.")
                    return mock_data
            except Exception as e:
                logger.error(f"Error leyendo mock file: {e}")

        # Delegar al proveedor
        try:
            llm_response = target_provider.generate(prompt, expect_json=expect_json)

            # Determine provider name for logging
            provider_name = target_provider.__class__.__name__.replace("Provider", "").upper()

            if expect_json:
                logger.info(f"Cerebro Profundo ({provider_name}): {llm_response.get('decision', llm_response.get('score'))} - {llm_response.get('reasoning')}")
            else:
                logger.info(f"Cerebro Profundo ({provider_name}): Texto crudo recibido.")
            return llm_response

        except Exception as e:
            logger.error(f"Error en Cerebro Profundo: {e}", exc_info=True)

        # Default Neutral si falla todo
        return {"decision": "NEUTRAL", "score": 0.0, "reasoning": "Error en el análisis profundo", "confidence": 0}
