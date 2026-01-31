## Stability-Adjusted Fitness for Genetic Optimizer

### 🎯 Objetivo
Reducir el riesgo de sobreajuste (overfitting) en la optimización de parámetros de estrategia. Al penalizar estrategias que funcionan bien en promedio pero que son muy volátiles entre diferentes periodos, fomentamos la robustez y consistencia a largo plazo.

### 📝 Cambios Realizados
- `src/backtesting/engine.py`: `BacktestEngine.run` ahora acepta argumentos opcionales `start_date` y `end_date` para ejecutar simulaciones en ventanas de tiempo específicas. Se añadió lógica de filtrado del DataFrame.
- `src/learning/parameter_optimizer.py`: Se actualizó `StrategyParameterOptimizer` para implementar K-Fold Cross-Validation (con `n_folds=3` por defecto). La función de fitness ahora penaliza la desviación estándar de los resultados: `Fitness = Mean - (StdDev * stability_penalty)`.
- `tests/learning/test_stability.py`: Nuevo test unitario que verifica matemáticamente que el sistema prefiere estrategias estables.
- `tests/backtesting/test_engine.py`: Se actualizó para testear el filtrado por fechas y se corrigió un test obsoleto (`test_overrides`).

### 🧪 Testing
- Se ejecutó `python -m pytest tests/learning/test_stability.py` para validar la lógica de penalización.
- Se ejecutó `python -m pytest tests/backtesting/test_engine.py` para asegurar que el motor de backtest funciona correctamente con y sin fechas.
- Se ejecutó `python -m pytest tests/learning/test_integration_genetic.py` para asegurar que no hubo regresiones en el flujo completo.

### ⚠️ Notas
- El tiempo de optimización aumentará proporcionalmente al número de folds (x3 por defecto), pero la calidad de los parámetros encontrados debería ser superior.

### 🔗 Relacionado con
- Technical Debt: Mejora de robustez de optimización.
- Roadmap: Profitability Improvements (Adaptive Strategy Selection).
