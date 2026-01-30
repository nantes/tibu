## Backtest Engine Unit Tests & Confluence Bug Fix

### 🎯 Objetivo
Asegurar la estabilidad del módulo de backtesting (`src/backtesting/`) mediante la adición de pruebas unitarias, y resolver deuda técnica relacionada con pruebas obsoletas y bugs ocultos.

### 📝 Cambios Realizados
- `tests/backtesting/test_engine.py`: Se creó un nuevo conjunto de pruebas para `BacktestEngine` y `BacktestConfigManager`, verificando la inicialización del entorno, la carga de datos y la ejecución de simulaciones.
- `src/strategies/confluence.py`: Se corrigió un error crítico donde se intentaba acceder a un método inexistente (`get_config_value`) de `ConfigManager`. Se reemplazó por el método correcto `get_sentiment_config()`.
- `tests/learning/test_optimizer.py` y `tests/test_system_integrity.py`: Se eliminaron estos archivos ya que probaban código (`src.learning.optimizer`) que fue eliminado en iteraciones anteriores.

### 🧪 Testing
- Se ejecutó `python3 -m pytest tests/backtesting/test_engine.py` con éxito (6/6 pasados).
- Se ejecutó `python3 -m pytest tests/test_meta_agent.py` con éxito (6/6 pasados).
- Se verificó que la corrección en `confluence.py` permite que la simulación de backtest (y por ende el modo live) se ejecute sin errores de atributo.

### ⚠️ Notas
- Se requiere instalar las dependencias de `requirements.txt` (específicamente `pytest`, `pandas`, `pandas-ta`) para ejecutar las pruebas.

### 🔗 Relacionado con
- Technical Debt: Backtest Unit Tests (Completado)
- Technical Debt: Legacy Test Cleanup (Iniciado)
