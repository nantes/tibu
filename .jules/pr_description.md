## Prompt Optimization (Adaptive LLM Persona)

### 🎯 Objetivo
Habilitar la optimización evolutiva de los "Prompt Styles" (Personalidad) de los agentes LLM. Esto permite que el sistema adapte no solo sus parámetros numéricos y lógica booleana, sino también el sesgo analítico de sus modelos de lenguaje (ej. cambiar de un Gestor de Riesgos "Paranoico" a uno "Racional" según el régimen de mercado).

### 📝 Cambios Realizados
- `src/config/prompts.json`: Se definieron variaciones de prompts con claves sufijadas (ej. `risk_analyst_rational`, `growth_analyst_sustainable`).
- `src/learning/parameter_optimizer.py`: Se extendió el `StrategyParameterOptimizer` para soportar **parámetros categóricos** (listas de strings). Ahora puede evolucionar `risk_analyst_style` y `growth_analyst_style` seleccionando entre opciones predefinidas.
- `src/signals/llm_analysis.py`: Se actualizó `LLMAnalyzer` para construir dinámicamente la clave del prompt a utilizar (ej. `risk_analyst_{style}`) basándose en los parámetros optimizados inyectados por el `MetaAgent`.

### 🧪 Testing
- `tests/learning/test_parameter_optimizer.py`: Nuevo test unitario `test_categorical_parameters` verifica que el algoritmo genético inicializa y muta correctamente parámetros categóricos.
- `tests/signals/test_adaptive_prompts.py`: Nuevo conjunto de pruebas verifica que `LLMAnalyzer` selecciona el prompt correcto según la configuración y hace fallback al default si es necesario.
- Ejecutado `python -m pytest` pasando 7/7 tests.

### ⚠️ Notas
- Los prompts por defecto (`risk_analyst`, `growth_analyst`) se mantienen como fallback para asegurar retrocompatibilidad.
- La optimización de estos parámetros ocurrirá automáticamente en el próximo ciclo de `MetaAgent.optimize_strategy_parameters()`.

### 🔗 Relacionado con
- Roadmap: Prompt Optimization (LLM)
