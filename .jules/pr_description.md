## feat: implement comprehensive LLM Agent Performance Logging

### 🎯 Objetivo
Implementar un sistema de registro detallado para las decisiones tomadas por los agentes LLM ("Cerebro Profundo"). Esto es fundamental para habilitar la futura "Evolución Dinámica de Roles", permitiendo medir qué modelos (OpenAI, Anthropic, Ollama) funcionan mejor en qué roles (Risk, Growth, Portfolio).

### 📝 Cambios Realizados
- `src/database/manager.py`:
  - Creada tabla `llm_analysis_logs` para almacenar trazas de ejecución.
  - Añadida función `save_llm_analysis_log`.
- `src/signals/llm_analysis.py`:
  - Refactorizado `execute_reasoning_chain` para capturar metadatos (proveedor, modelo, tiempo de ejecución) de cada paso.
  - Ahora devuelve una estructura enriquecida con `trace`.
- `src/main.py`:
  - Integrado el guardado de logs en el ciclo de análisis principal.
  - Generación de `session_id` único por ciclo.
- `tests/test_agentic_reasoning.py`:
  - Actualizados tests unitarios para soportar la nueva lógica y mocks.

### 🧪 Testing
- **Unit Testing:** `pytest tests/test_agentic_reasoning.py` pasó exitosamente (tras corregir mocks).
- **Integration Testing:** Se ejecutó un script `verify_db_logging.py` que simuló un ciclo de análisis, guardó el log en una DB de prueba y verificó la integridad de los datos JSON almacenados.

### 🔗 Relacionado con
- Roadmap: **Dynamic Role Evolution** (Step 1: Measurement)
