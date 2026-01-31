## Adaptive Optimization of Risk & Volatility Parameters

### 🎯 Objetivo
Permitir que el sistema autónomo optimice dinámicamente sus parámetros de gestión de riesgo (Multiplicadores ATR para SL/TP) y filtros de volatilidad, adaptándolos a cada régimen de mercado (Uptrend, Downtrend, Sideways). Anteriormente, estos valores eran estáticos o hardcoded, limitando la adaptabilidad del bot.

### 📝 Cambios Realizados
- `src/learning/parameter_optimizer.py`: Refactorización mayor para soportar optimización de parámetros de punto flotante (`float`). Se añadieron `sl_atr_multiplier`, `tp_atr_multiplier`, `volatility_min_threshold` y `volatility_max_threshold` al espacio genético.
- `src/backtesting/engine.py`: Se eliminó la deuda técnica de umbrales de volatilidad hardcoded (0.5, 5.0). Ahora respeta los overrides de parámetros optimizados durante las simulaciones.
- `src/main.py`: `TiburonBot` ahora inyecta los parámetros optimizados en `_execute_trade` y en la generación de señales de volatilidad, asegurando que la ejecución en vivo refleje la evolución aprendida.
- `tests/learning/test_optimizer_floats.py`: Nuevos tests unitarios para verificar la mutación e inicialización de floats.
- `tests/backtesting/test_engine_overrides.py`: Nuevos tests de integración para verificar que el motor de backtest aplica correctamente los overrides.

### 🧪 Testing
- Se ejecutaron nuevos tests `tests/learning/test_optimizer_floats.py` pasando correctamente.
- Se ejecutaron tests de regresión `tests/backtesting/test_engine.py` y `tests/test_main.py` pasando correctamente.
- Se verificó mediante `test_engine_overrides.py` que los valores inyectados realmente alteran la lógica de cálculo (llamadas a mocks).

### ⚠️ Notas
- Este cambio hace que la gestión de riesgo sea dinámica y dependiente de la optimización periódica. Si la optimización converge a valores extremos (ej. SL muy ajustado), podría afectar el rendimiento. Los rangos se han limitado conservadoramente (SL mult 1.0-5.0).

### 🔗 Relacionado con
- Technical Debt: Hardcoded volatility thresholds in BacktestEngine.
- Roadmap: Expand adaptive optimization to other "hard" parameters.
