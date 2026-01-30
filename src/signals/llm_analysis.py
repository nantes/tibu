import logging
import json
import os
import requests
import re
from abc import ABC, abstractmethod
from src.config.manager import ConfigManager
from src.utils.decorators import retry_with_backoff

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
        response = requests.post(self.base_url, json=payload, timeout=30)
        response.raise_for_status()
        return response.json()

    def generate(self, prompt: str) -> dict:
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "format": "json"
            }

            result = self._send_request(payload)
            raw_response = result.get("response", "{}")

            # Intentar extraer bloque JSON si está envuelto en markdown
            json_match = re.search(r'```json\s*(.*?)\s*```', raw_response, re.DOTALL)
            if json_match:
                cleaned_response = json_match.group(1)
            else:
                cleaned_response = raw_response.strip()
                if cleaned_response.startswith('```') and cleaned_response.endswith('```'):
                     cleaned_response = cleaned_response[3:-3].strip()
                     if cleaned_response.startswith('json'):
                         cleaned_response = cleaned_response[4:].strip()

            return json.loads(cleaned_response)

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


class LLMAnalyzer:
    """
    Cerebro Profundo: Uses an LLM to perform high-level reasoning over market data.
    Now supports multiple providers via the Singularity Protocol.
    """
    def __init__(self, model=None):
        self.config_manager = ConfigManager()

        llm_config = self.config_manager.get_llm_config()

        # Determine provider
        self.provider_type = llm_config.get("provider", "ollama")

        # Determine model (argument overrides config for backward compatibility, though config is preferred)
        config_model = llm_config.get("model", "llama3")
        self.model = model if model else config_model

        self.provider = self._initialize_provider(llm_config)
        logger.info(f"LLMAnalyzer initialized with provider: {self.provider_type}, model: {self.model}")

    def _initialize_provider(self, config: dict) -> LLMProvider:
        if self.provider_type == "openai":
            openai_config = config.get("openai", {})
            api_key = os.getenv("OPENAI_API_KEY") or openai_config.get("api_key")
            # Model in specific config overrides general model
            model = openai_config.get("model", self.model)
            return OpenAIProvider(api_key=api_key, model=model)

        elif self.provider_type == "ollama":
            ollama_config = config.get("ollama", {})
            base_url = ollama_config.get("base_url", "http://localhost:11434/api/generate")
            model = ollama_config.get("model", self.model)
            return OllamaProvider(base_url=base_url, model=model)

        else:
            logger.warning(f"Unknown provider '{self.provider_type}'. Fallback to Ollama.")
            return OllamaProvider(base_url="http://localhost:11434/api/generate", model=self.model)

    def _generate_prompt(self, context_data: dict) -> str:
        """
        Creates a detailed prompt for the LLM based on current market context.
        """
        prompt = f"""
        Actúa como un trader experto de fondos de cobertura y analista cuantitativo.
        Tu tarea es analizar el estado actual de {context_data.get('asset', 'el activo')} y dar una recomendación clara.

        DATOS DEL MERCADO:
        - Régimen de Mercado: {context_data.get('regime')}
        - Precio Actual: {context_data.get('price')}
        - Tendencia Técnica: {context_data.get('technical_signal')} (1: Alcista, -1: Bajista, 0: Neutral)
        - Sentimiento Social (Fusión): {context_data.get('sentiment_score')} (Frenesí: {context_data.get('frenzy_mode')})
        - Derivados: Funding Rate: {context_data.get('funding_rate')}, Open Interest: {context_data.get('open_interest')}
        - On-chain: {context_data.get('onchain_signal')}
        - Visión Artificial (Patrones): {context_data.get('vision_patterns')}
        - Noticias Recientes: {context_data.get('news_headlines', 'No hay noticias recientes')}

        INSTRUCCIONES:
        1. Evalúa la confluencia de estos factores.
        2. Identifica riesgos ocultos o divergencias.
        3. Proporciona una recomendación: LONG, SHORT o NEUTRAL.
        4. Justifica brevemente tu respuesta.

        RESPUESTA FORMATEADA EN JSON:
        {{
            "decision": "LONG" | "SHORT" | "NEUTRAL",
            "reasoning": "Tu explicación aquí",
            "confidence": 0.0 a 1.0
        }}
        """
        return prompt

    def analyze_sentiment(self, asset: str, headlines: list) -> dict:
        """
        Analiza un conjunto de titulares de noticias y devuelve un sentimiento y razonamiento.
        """
        headlines_str = "\n- ".join(headlines)
        prompt = f"""
        Actúa como un analista de sentimiento de mercado experto en criptomonedas.
        Analiza los siguientes titulares de noticias para {asset} y determina el sentimiento general.

        TITULARES:
        - {headlines_str}

        INSTRUCCIONES:
        1. Determina si el sentimiento general es alcista (Bullish), bajista (Bearish) o neutral.
        2. Proporciona una puntuación de sentimiento entre -1.0 (muy bajista) y 1.0 (muy alcista).
        3. Justifica brevemente tu respuesta.

        RESPUESTA FORMATEADA EN JSON:
        {{
            "score": 0.0,
            "decision": "BULLISH" | "BEARISH" | "NEUTRAL",
            "reasoning": "Tu explicación aquí"
        }}
        """
        return self._call_llm(prompt)

    def get_llm_signal(self, context_data: dict) -> dict:
        """
        Sends the prompt to the LLM and parses the response.
        """
        prompt = self._generate_prompt(context_data)
        return self._call_llm(prompt)

    def _call_llm(self, prompt: str) -> dict:
        """
        Helper method to call the configured provider or use mock.
        """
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
            llm_response = self.provider.generate(prompt)

            # Log decision
            logger.info(f"Cerebro Profundo ({self.provider_type.upper()}): {llm_response.get('decision', llm_response.get('score'))} - {llm_response.get('reasoning')}")
            return llm_response

        except Exception as e:
            logger.error(f"Error en Cerebro Profundo: {e}", exc_info=True)

        # Default Neutral si falla todo
        return {"decision": "NEUTRAL", "score": 0.0, "reasoning": "Error en el análisis profundo", "confidence": 0}
