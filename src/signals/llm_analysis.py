import logging
import json
import os
import requests
from src.config.manager import ConfigManager

logger = logging.getLogger(__name__)

OLLAMA_URL = "http://localhost:11434/api/generate"
MOCK_FILE = "data/llm_mock_response.json"

class LLMAnalyzer:
    """
    Cerebro Profundo: Uses an LLM to perform high-level reasoning over market data.
    """
    def __init__(self, model="llama3"):
        self.config_manager = ConfigManager()
        self.model = model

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
        Helper method to call Ollama or use mock.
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

        # Si no hay mock, intentamos llamar a Ollama
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "format": "json"
            }
            response = requests.post(OLLAMA_URL, json=payload, timeout=30)
            if response.status_code == 200:
                result = response.json()
                llm_response = json.loads(result.get("response", "{}"))
                logger.info(f"Cerebro Profundo (LLM): {llm_response.get('decision', llm_response.get('score'))} - {llm_response.get('reasoning')}")
                return llm_response
            else:
                logger.warning(f"Ollama no disponible (Status: {response.status_code}).")
        except Exception as e:
            logger.error(f"Error conectando con Ollama: {e}")

        # Default Neutral si falla todo
        return {"decision": "NEUTRAL", "score": 0.0, "reasoning": "Error en el análisis profundo", "confidence": 0}
