# Memoria de Iteraciones

## Última Iteración: [CURRENT_DATE]
### Tarea elegida: Restoration of Missing Data Fetchers
### Razón de elección: Resolver discrepancia crítica entre documentación/código y realidad (archivos faltantes) que causaba errores en `EcosystemAnalyzer`.
### Cambios realizados:
- `src/data/macro_fetcher.py`: Re-implementación usando `yfinance` para datos macro.
- `src/data/mexc_fetcher.py`: Re-implementación usando `requests` para velas de MEXC.
- `.gitignore`: Corrección de `data/` a `/data/` para permitir trackear `src/data/`.
- `tests/data/`: Añadidos tests unitarios para los nuevos fetchers.
### Problemas encontrados:
- `.gitignore` estaba ignorando incorrectamente el código fuente en `src/data/`.
### Ideas para próximas iteraciones:
- Implementar "Advanced LLM Reasoning Chains".
- Migrar completamente `price_fetcher` para usar `mexc_fetcher` si se desea eliminar dependencia de Binance.

---
# Memoria de Iteraciones

## Última Iteración: [CURRENT_DATE]
### Tarea elegida: Migrate to google-genai SDK
### Razón de elección: Resolver deuda técnica prioritaria para eliminar advertencias de deprecación y asegurar estabilidad futura.
### Cambios realizados:
- `requirements.txt`: Reemplazo de `google-generativeai` por `google-genai`.
- `src/signals/llm_analysis.py`: Refactorización de `GeminiProvider` para usar la nueva clase `genai.Client` y `generate_content` con configuración de tipos.
- `tests/test_new_llm_providers.py`: Actualización de mocks y tests para reflejar la nueva estructura del SDK.
### Problemas encontrados:
- La búsqueda de documentación fue limitada, se requirió exploración manual de la librería instalada.
### Ideas para próximas iteraciones:
- Implementar "Advanced LLM Reasoning Chains" (Chain of Thought).
- Validar integración con modelos Gemini 1.5 Pro en producción.

---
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
