## Alerting on Parameter Drift

### 🎯 Objetivo
Mejorar la observabilidad y seguridad del sistema adaptativo implementando un sistema de alertas cuando los parámetros de estrategia optimizados (ej. RSI length) cambian drásticamente entre iteraciones. Esto permite al operador humano detectar cambios radicales en el comportamiento del bot (Drift) que podrían indicar inestabilidad o condiciones de mercado extremas.

### 📝 Cambios Realizados
- `src/learning/meta_agent.py`: Actualizado el método `optimize_strategy_parameters` para comparar los nuevos parámetros optimizados con los anteriores. Si el cambio porcentual supera el umbral del 20%, se envía una alerta vía Telegram.
- `tests/test_meta_agent.py`: Añadido test `test_optimize_strategy_parameters_detects_drift_and_alerts` para verificar la lógica de detección de drift y el envío de alertas.
- `tests/learning/test_parameter_optimizer.py`: Actualizados los tests para reflejar que `StrategyParameterOptimizer.optimize` ahora retorna una tupla `(params, fitness)` y corregido un bug en el test de fitness debido a cambios previos en K-Fold CV.

### 🧪 Testing
- Se ejecutaron los tests unitarios con `pytest`:
    - `tests/test_meta_agent.py`: Verificado que la alerta se envía correctamente cuando el cambio es > 20% y no se envía cuando es menor o nulo.
    - `tests/learning/test_parameter_optimizer.py`: Verificado que el optimizador funciona correctamente y los tests pasan.

### ⚠️ Notas
- Requiere que las notificaciones de Telegram estén habilitadas en `config.json` para recibir las alertas.

### 🔗 Relacionado con
- Technical Debt: Fix regression in `test_parameter_optimizer.py`.
- Roadmap: Observabilidad del sistema adaptativo.
