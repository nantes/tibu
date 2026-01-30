## Backtest Engine Modularization (Architecture Refactor)

### 🎯 Objetivo
Transformar el script monolítico de backtesting (`shark_tank/run_backtest.py`) en un módulo reutilizable y programático (`src/backtesting/engine.py`). Esto es un requisito previo crítico para el Roadmap item "Adaptive Strategy Selection", permitiendo que el `MetaAgent` ejecute simulaciones con diferentes parámetros para evolucionar la estrategia automáticamente. Además, se repara la funcionalidad de backtest que dependía del módulo eliminado `src.learning.optimizer`.

### 📝 Cambios Realizados
- `src/backtesting/engine.py`: Nueva clase `BacktestEngine` que encapsula el ciclo de simulación.
- `src/backtesting/engine.py`: Implementación de `BacktestConfigManager` (wrapper) para permitir la inyección de parámetros y overrides en tiempo de ejecución sin alterar el singleton `ConfigManager`.
- `shark_tank/run_backtest.py`: Refactorización completa para utilizar el nuevo motor.
- `AGENTS.md`: Actualización de documentación y registro de cambios.

### 🧪 Testing
- Se ejecutó `python3 shark_tank/run_backtest.py` verificando que la simulación se completa exitosamente y genera métricas de rendimiento (Retorno: 5.72%, Trades: 20).
- Se verificó que el motor maneja correctamente la falta de datos históricos y genera logs apropiados.

### ⚠️ Notas
- Se habilitó condicionalmente el aprendizaje del `MetaAgent` dentro del backtest para replicar la funcionalidad original.
- Se instalaron las dependencias faltantes (`pandas`, `pandas-ta`, etc.) requeridas para el funcionamiento del módulo.

### 🔗 Relacionado con
- Technical Debt: Backtest Refactoring
- Roadmap: Adaptive Strategy Selection
