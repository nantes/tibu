## Implement Anthropic (Claude) and Gemini Support

### 🎯 Objetivo
Ampliar las capacidades del "Cerebro Profundo" (`LLMAnalyzer`) integrando soporte nativo para Anthropic (Claude 3 Opus/Sonnet) y Google Gemini (1.5 Pro). Esto permite al usuario elegir entre una gama más amplia de modelos de IA para el análisis de mercado.

### 📝 Cambios Realizados
- `src/signals/llm_analysis.py`:
    - Implementada clase `AnthropicProvider` usando el SDK oficial de Anthropic.
    - Implementada clase `GeminiProvider` usando `google-generativeai`.
    - Actualizada la lógica de inicialización en `LLMAnalyzer` para reconocer los nuevos proveedores.
- `config.json`: Añadidas plantillas de configuración para `anthropic` y `gemini`.
- `requirements.txt`: Añadidas dependencias `anthropic` y `google-generativeai`.

### 🧪 Testing
- Se creó `tests/test_new_llm_providers.py` para verificar:
    - Inicialización correcta de proveedores basada en config.
    - Llamadas a API simuladas (Mocking) para Anthropic y Gemini.
    - Extracción correcta de JSON de las respuestas (incluyendo fallback para Markdown).
    - Manejo de errores y fallbacks (ej. Gemini regex fallback).

### ⚠️ Notas
- Se detectó una advertencia de deprecación en `google-generativeai`. Se ha añadido al Technical Debt en `AGENTS.md` para futura migración a `google.genai`.

### 🔗 Relacionado con
- Technical Debt: Google GenAI Deprecation
- Roadmap: Support for Anthropic/Gemini (Completado)
