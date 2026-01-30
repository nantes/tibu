# Memoria de Iteraciones

## Última Iteración: [CURRENT_DATE]
### Tarea elegida: Multi-Model Agent Debate
### Razón de elección: Completar el siguiente paso lógico en el roadmap para mejorar la inteligencia del bot, permitiendo la especialización de modelos por tarea.
### Cambios realizados:
- `src/signals/llm_analysis.py`: Refactorizado `LLMAnalyzer` para soportar múltiples instancias de proveedores y selección dinámica por rol (`_get_provider_for_role`). Actualizada lógica de inicialización para manejar defaults de proveedores correctamente.
- `config.json`: Añadida sección `agent_roles` en la configuración LLM.
- `tests/test_agentic_reasoning.py`: Añadido test unitario para verificar la asignación correcta de proveedores en la cadena de razonamiento.
- `AGENTS.md`: Movido item de roadmap a Recent Fixes.
### Problemas encontrados:
- La lógica inicial de `_initialize_provider` causaba una regresión donde el modelo default "llama3" sobrescribía los defaults específicos de proveedores como Anthropic. Se corrigió priorizando la configuración del proveedor si el modelo solicitado era el genérico.
- Hubo confusión inicial con la instalación de `requests` en el entorno de test, resuelto asegurando el uso del mismo intérprete python.
### Ideas para próximas iteraciones:
- Implementar "Dynamic Role Evolution" (Roadmap).

---
# Memoria de Iteraciones

## Última Iteración: [CURRENT_DATE]
### Tarea elegida: Restoration of Whale Alert Fetcher
### Razón de elección: Resolver un bug crítico/deuda técnica donde un archivo importado (`src/data/whale_alert_fetcher.py`) estaba ausente del sistema de archivos, impidiendo la ejecución correcta.
### Cambios realizados:
- `src/data/whale_alert_fetcher.py`: Implementada la clase `WhaleAlertFetcher` con reintentos y soporte de API Key.
- `tests/data/test_whale_alert_fetcher.py`: Añadidos tests unitarios con mocking de `requests`.
- `.env.example`: Añadida variable `WHALE_ALERT_API_KEY`.
- `AGENTS.md`: Actualizada sección de Recent Fixes.
### Problemas encontrados:
- La documentación del API de Whale Alert no era accesible directamente, se dedujo y verificó el endpoint `https://api.whale-alert.io/v1/transactions` usando `curl`.
- El entorno de pruebas inicial falló por falta de `requests`, se solucionó reinstalando `requirements.txt`.
### Ideas para próximas iteraciones:
- Implementar "Multi-Model Agent Debate" (Roadmap).

---
# Memoria de Iteraciones

## Última Iteración: [CURRENT_DATE]
### Tarea elegida: Advanced LLM Reasoning Chains (Agentic Mode)
### Razón de elección: Cumplir con un item del Roadmap para mejorar la capacidad de análisis y toma de decisiones del bot mediante razonamiento avanzado (Chain of Thought).
### Cambios realizados:
- `src/signals/llm_analysis.py`: Implementado `execute_reasoning_chain` y métodos de generación de prompts para 3 agentes (Riesgo, Oportunidad, Síntesis). Actualizado `__init__` y `get_llm_signal` para soportar `reasoning_mode`.
- `config.json`: Añadido parámetro `reasoning_mode` (default: "simple") para activar el modo agéntico.
- `tests/test_agentic_reasoning.py`: Creado test unitario para verificar la lógica de la cadena de razonamiento y el fallback.
### Problemas encontrados:
- Los tests fallaban inicialmente porque `_call_llm` usaba un archivo mock estático si existía. Se solucionó haciendo mock de `os.path.exists` en el test.
- El fallback de `execute_reasoning_chain` no se activaba fácilmente con mocks de `provider.generate` porque `_call_llm` captura excepciones. Se ajustó el test para simular fallos en la generación de prompts.
### Ideas para próximas iteraciones:
- Implementar "Multi-Model Agent Debate" para asignar diferentes modelos a cada paso de la cadena.

---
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
