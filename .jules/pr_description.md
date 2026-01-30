## Dynamic Role Evolution (Meta-Agent)

### 🎯 Objetivo
Implementar un sistema "Meta-Agente" que analice el rendimiento de diferentes modelos de LLM (Ollama, OpenAI, Anthropic, Gemini) en roles específicos (Analista de Riesgo, Analista de Crecimiento, Gestor de Portafolio) y reasigne dinámicamente los roles en la configuración para optimizar la inteligencia colectiva del sistema.

### 📝 Cambios Realizados
- `src/database/manager.py`: Se añadió la columna `session_id` a la tabla `trade_log` y la lógica de migración correspondiente para vincular operaciones con sesiones de análisis LLM.
- `src/trade_recorder/recorder.py`: Actualizada la función `record_trade` para aceptar y guardar el `session_id`.
- `src/main.py`: Integración del `session_id` desde `_run_analysis_cycle` hasta `record_trade`. Inicialización e integración del `MetaAgent` en el ciclo principal.
- `src/config/manager.py`: Implementado el método `save_llm_roles` para persistir cambios dinámicos en la configuración de roles (`agent_roles`) en `config.json`.
- `src/learning/meta_agent.py`: Creación de la clase `MetaAgent` que evalúa el rendimiento (Win Rate) de cada modelo por rol y ejecuta la optimización si se detecta una mejora significativa.

### 🧪 Testing
- Se creó `tests/test_meta_agent.py` que simula una base de datos con operaciones vinculadas a sesiones LLM y verifica que:
    1. `evaluate_performance` calcula correctamente las tasas de victoria por modelo.
    2. `optimize_roles` detecta un modelo superior y llama a `save_llm_roles` con la configuración actualizada.
- Todos los tests pasaron exitosamente.

### ⚠️ Notas
- Requiere que `pandas` esté instalado (ya incluido en requirements).
- La optimización de roles ocurre al final de cada ciclo completo de análisis.

### 🔗 Relacionado con
- Roadmap: **Dynamic Role Evolution (Meta-Agent)**
