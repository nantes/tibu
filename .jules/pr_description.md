## feat: make timeframe alignment thresholds configurable and fix parameter injection

### 🎯 Objetivo
Hacer configurables los umbrales de RSI (Overbought/Oversold) utilizados en la alineación de marcos temporales secundarios (`ConfluenceStrategy`) para permitir su optimización adaptativa. Además, corregir un bug crítico donde los parámetros optimizados (ej. `rsi_len`) no se estaban inyectando en la estrategia durante la ejecución en vivo ni en el backtesting.

### 📝 Cambios Realizados
- `src/strategies/confluence.py`: Se reemplazaron los valores hardcoded (70/30) por parámetros de instancia `secondary_rsi_overbought` y `secondary_rsi_oversold` con defaults seguros.
- `src/learning/parameter_optimizer.py`: Se añadieron los nuevos parámetros al espacio de búsqueda genética.
- `src/backtesting/engine.py`: Se actualizó el bucle de simulación para inyectar correctamente los parámetros optimizados (overrides) en el constructor de la estrategia.
- `src/main.py`: Se actualizó el ciclo de análisis para recuperar e inyectar los parámetros optimizados desde `ConfigManager` hacia la estrategia y la generación de señales técnicas.

### 🧪 Testing
- Se creó `tests/backtesting/test_parameter_injection.py` validando que `ConfluenceStrategy` cambia su decisión de veto basada en los umbrales configurados.
- Se ejecutó `tests/backtesting/test_engine.py` para asegurar no regresión en el motor de backtest.
- Se ejecutó `tests/test_main.py` para verificar la estabilidad del bucle principal.

### ⚠️ Notas
- Este cambio habilita que el sistema aprenda cuándo ser más agresivo o conservador con la tendencia secundaria.

### 🔗 Relacionado con
- Technical Debt: Hardcoded values in Strategy logic.
- Bug Fix: Optimized parameters ignored in execution.
