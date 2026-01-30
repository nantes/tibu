# Memoria de Iteraciones

## Última Iteración: [CURRENT_DATE]
### Tarea elegida: Support for Anthropic/Gemini
### Razón de elección: Continuación natural de la refactorización `LLMProvider` para ampliar las capacidades cognitivas del bot con modelos de primer nivel (Claude 3, Gemini 1.5).
### Cambios realizados:
- `requirements.txt`: Añadidas dependencias `anthropic` y `google-generativeai`.
- `config.json`: Añadidas secciones de configuración para `anthropic` y `gemini`.
- `src/signals/llm_analysis.py`: Implementadas clases `AnthropicProvider` y `GeminiProvider` con lógica de generación y extracción de JSON. Actualizada la factoría `LLMAnalyzer`.
- `tests/test_new_llm_providers.py`: Añadidos tests unitarios con mocking para verificar la integración.
### Problemas encontrados:
- Advertencia de deprecación de `google.generativeai` en favor de `google.genai`. Se ha documentado como deuda técnica.
### Ideas para próximas iteraciones:
- Migrar a `google.genai` para eliminar la advertencia de deprecación.
- Implementar "Advanced LLM Reasoning Chains" aprovechando las ventanas de contexto largas de Gemini 1.5 Pro.

---
