## Implement Fear & Greed Historical Persistence

### 🎯 Objetivo
Habilitar la persistencia histórica del índice Fear & Greed en la base de datos para mejorar la fidelidad de las simulaciones de backtesting y la optimización de estrategias, resolviendo una deuda técnica crítica donde se asumía un valor neutral por defecto.

### 📝 Cambios Realizados
- `src/fear_greed/fetcher.py`: Implementada `get_fear_and_greed_history` para obtener datos históricos.
- `src/database/manager.py`: Modificado esquema de `market_data` para incluir `fear_greed_index` y actualizada `save_timeseries_data` para fusionar datos diarios de F&G con datos de mercado intradía.
- `src/main.py`: Actualizado el ciclo de análisis para obtener y persistir el historial de F&G junto con otras métricas.
- `src/backtesting/engine.py`: Actualizado `_generate_data_from_db` para leer y utilizar el valor real almacenado de F&G.
- `tests/test_fng_persistence.py`: Test de integración para persistencia de DB.
- `tests/backtesting/test_data_generation.py`: Test unitario para generación de datos de backtest.

### 🧪 Testing
- Se ejecutó `python -m pytest tests/test_fng_persistence.py` verificando que los datos de F&G se guardan y alinean correctamente por fecha en la base de datos SQLite.
- Se ejecutó `python -m pytest tests/backtesting/test_data_generation.py` verificando que `BacktestEngine` genera correctamente el archivo CSV de datos maestros utilizando los valores de `fear_greed_index` de la DB.

### ⚠️ Notas
- Los datos antiguos en la base de datos tendrán `NULL` en la columna `fear_greed_index` hasta que se reescriban o se implemente un backfill (marcado como deuda técnica menor).
- La migración de base de datos es automática (agrega la columna si no existe).

### 🔗 Relacionado con
- Technical Debt: Fear & Greed Persistence
- Roadmap: Profitability Improvements (Mejora de fidelidad de backtest)
