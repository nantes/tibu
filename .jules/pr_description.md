## Adaptive Strategy Selection (Parameter Optimization)

### 🎯 Objetivo
Permitir que el Meta-Agent evolucione autónomamente los parámetros de configuración de los indicadores técnicos (como `rsi_len`, `sma_len`, `bband_len`) basándose en backtesting simulado, adaptándose mejor a diferentes regímenes de mercado.

### 📝 Cambios Realizados
- `src/learning/parameter_optimizer.py`: Implementación de `StrategyParameterOptimizer`, un algoritmo genético que busca la combinación óptima de parámetros maximizando el retorno ajustado al riesgo.
- `src/backtesting/engine.py`: Optimización de rendimiento moviendo la carga de datos al inicio (`__init__`) para evitar I/O repetitivo durante la evolución genética. Resolución de dependencia circular con `MetaAgent`.
- `src/learning/meta_agent.py`: Integración del optimizador. Nuevo método `optimize_strategy_parameters` que orquesta la optimización por régimen de mercado.
- `src/config/manager.py`: Nuevo método `save_optimized_parameters` para persistir los hallazgos en `config.json`.

### 🧪 Testing
- `tests/learning/test_parameter_optimizer.py`: Verificación unitaria de la inicialización, evaluación de fitness (mockeada) y flujo de optimización.
- `tests/backtesting/test_engine.py`: Verificación de regresión del motor de backtest.
- Backtesting manual simulado verificando que `BacktestEngine` reutiliza el dataframe.

### ⚠️ Notas
- El optimizador asume que existe un archivo de datos históricos en `data/master_ocean.csv` para realizar el backtest. Si no existe, omite la optimización.
- Se utiliza una base de datos en memoria (`:memory:`) para los backtests del optimizador para no interferir con la base de datos de producción.

### 🔗 Relacionado con
- Roadmap: Adaptive Strategy Selection
- Feature: Self-optimizing Agents
