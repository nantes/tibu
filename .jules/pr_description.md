## Fix: Correct Parameter Optimization Override Logic

### 🎯 Objetivo
Corregir un defecto en la lógica de optimización de parámetros de estrategia donde los parámetros generados por el algoritmo genético no se aplicaban correctamente durante la simulación de backtest, haciendo que la optimización fuera inefectiva. Además, asegurar que al probar parámetros para un régimen (ej. Uptrend), la configuración para otros regímenes (ej. Downtrend) no se pierda.

### 📝 Cambios Realizados
- `src/backtesting/engine.py`: Se modificó `BacktestConfigManager.get_optimized_parameters`. Ahora verifica si la clave del régimen existe dentro de los overrides antes de devolver el valor. Si no existe, hace fallback correctamente a `self._real_config`, preservando la configuración base para otros regímenes.
- `src/learning/parameter_optimizer.py`: Se actualizó `StrategyParameterOptimizer` para rastrear el `current_regime` y estructurar los overrides como `{regime: params}` en lugar de un diccionario plano. Esto asegura que `BacktestConfigManager` pueda resolver correctamente los parámetros para el régimen que se está optimizando.

### 🧪 Testing
- **Unit Test Actualizado:** `tests/learning/test_parameter_optimizer.py` ahora verifica que `backtest_engine.run` sea llamado con la estructura correcta `{'Regime': params}`.
- **Nuevo Unit Test:** `tests/backtesting/test_config_fallback.py` valida explícitamente que `BacktestConfigManager` devuelve overrides cuando existen y cae a la configuración real cuando no, evitando regresiones en la gestión de configuración.
- Se ejecutaron ambos tests y pasaron exitosamente.

### 🔗 Relacionado con
- Technical Debt: Fix parameter optimization logic introduced in previous iterations.
- Roadmap: Adaptive Strategy Selection (Parameters)
