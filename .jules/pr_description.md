## LLM Sentiment Integration (Ollama)

### 🎯 Objetivo
Mejorar la capacidad del bot para analizar el sentimiento del mercado integrando modelos LLM locales (Ollama) para analizar titulares de noticias, superando la precisión de VADER y reduciendo costos de API. Se asegura que la integración sea robusta ante fallos de red y respuestas malformadas.

### 📝 Cambios Realizados
- `src/signals/llm_analysis.py`:
    - Implementado decorador `@retry_with_backoff` para llamadas a Ollama con reintentos exponenciales.
    - Añadida lógica de limpieza de respuestas JSON (regex) para manejar bloques Markdown (` ```json `) que los LLMs suelen incluir.
    - Manejo de excepciones específico para timeouts y errores de decodificación JSON.
- `tests/signals/test_llm_analysis.py`:
    - Nueva suite de pruebas unitarias para `LLMAnalyzer` cubriendo:
        - Respuestas JSON limpias.
        - Respuestas envueltas en Markdown.
        - Fallos de red (retries y fallback).
        - JSON malformado.
- `tests/sentiment/test_analyzer.py`:
    - Añadido test de integración `test_llm_sentiment_integration` para verificar que `SentimentAnalyzer` delega el análisis al LLM cuando está configurado.

### 🧪 Testing
- Ejecución exitosa de `python3 -m pytest tests/signals/test_llm_analysis.py` validando la robustez del cliente LLM.
- Ejecución exitosa de `python3 -m pytest tests/sentiment/test_analyzer.py` validando la integración en el flujo de sentimiento.

### ⚠️ Notas
- Requiere un servidor Ollama corriendo en `http://localhost:11434` para funcionar en producción (el código usa mocks o fallbacks si no está disponible).
- Configurable mediante `config.json` (sección `llm` y `sentiment.llm_sentiment_enabled`).

### 🔗 Relacionado con
- Roadmap: LLM Sentiment Integration.
