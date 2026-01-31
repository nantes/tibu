# Memoria de Iteraciones

## Última Iteración: 2026-02-06
### Tarea elegida: Adaptive Strategy Selection (Parameters)
### Razón de elección: Continuar con el roadmap para permitir que el Meta-Agent optimice los parámetros de los indicadores (ej. `rsi_len`) además de los pesos, mejorando la adaptabilidad del sistema.
### Cambios realizados:
- `src/backtesting/engine.py`: Refactorizado para pre-cargar el CSV de datos en `__init__` y usar una copia en `run`, mejorando el rendimiento para iteraciones repetitivas. Se solucionó una dependencia circular importando `MetaAgent` dentro de `run`.
- `src/learning/parameter_optimizer.py`: Creado el módulo `StrategyParameterOptimizer` que implementa un Algoritmo Genético para evolucionar parámetros de estrategia usando `BacktestEngine` para evaluar el fitness (Risk-Adjusted Return).
- `src/learning/meta_agent.py`: Integrado `StrategyParameterOptimizer` mediante el método `optimize_strategy_parameters`.
- `src/config/manager.py`: Añadido método `save_optimized_parameters` para persistir los cambios en `config.json`.
- `tests/learning/test_parameter_optimizer.py`: Añadidos tests unitarios para verificar la lógica de optimización.
### Problemas encontrados:
- Dependencia circular entre `BacktestEngine` y `MetaAgent` resuelta moviendo el import.
- Necesidad de asegurar que `BacktestEngine` tenga datos cargados antes de correr; se añadieron checks.
### Ideas para próximas iteraciones:
- Automatizar la generación de `data/master_ocean.csv` desde la base de datos para que el optimizador siempre tenga datos frescos.

---

## Última Iteración: 2026-02-07
### Tarea elegida: Backtest Data Self-Healing
### Razón de elección: Resolver la deuda técnica crítica donde el motor de backtest fallaba si `data/master_ocean.csv` no existía, impidiendo la optimización de estrategias.
### Cambios realizados:
- `src/backtesting/engine.py`: Implementado el método `_generate_data_from_db`. Si el CSV de datos no se encuentra, el motor se conecta automáticamente a la base de datos principal (`data/tiburon_lair.db`), extrae el historial de precios y métricas (mapeando columnas y calculando sentimiento fusionado), y regenera el archivo CSV.
- `tests/verify_data_generation.py`: Script de verificación temporal creado y ejecutado exitosamente para confirmar la generación de datos.
### Problemas encontrados:
- Falta de persistencia histórica del índice Fear & Greed en la base de datos, lo que obligó a usar un valor por defecto (50) en los datos regenerados. Se documentó como nueva deuda técnica.
### Ideas para próximas iteraciones:
- Añadir tabla o columna para historizar Fear & Greed y mejorar la fidelidad del backtest.

---

## Última Iteración: 2026-02-07 (2)
### Tarea elegida: Fear & Greed Historical Persistence
### Razón de elección: Resolver la deuda técnica identificada en la iteración anterior para mejorar la fidelidad del backtesting y la optimización de estrategias que dependen del sentimiento de mercado.
### Cambios realizados:
- `src/fear_greed/fetcher.py`: Implementada la función `get_fear_and_greed_history` para obtener datos históricos de la API.
- `src/database/manager.py`: Añadida la columna `fear_greed_index` a la tabla `market_data` y actualizada la lógica de `save_timeseries_data` para fusionar y persistir el historial de F&G.
- `src/main.py`: Integrada la llamada a `get_fear_and_greed_history` en el bucle principal y su paso a `save_timeseries_data`.
- `src/backtesting/engine.py`: Actualizado `_generate_data_from_db` para utilizar la columna `fear_greed_index` almacenada en lugar de un valor estático por defecto.
- `tests/test_fng_persistence.py`: Creado test de integración para verificar la correcta persistencia y fusión de datos.
- `tests/backtesting/test_data_generation.py`: Creado test unitario para verificar que el motor de backtest genera correctamente el CSV con los datos de F&G.
### Problemas encontrados:
- Problemas iniciales con `pytest` no encontrando módulos debido a discrepancias en el entorno virtual, resuelto invocando `python -m pytest`.
- Problemas al mockear `ConfigManager` en los tests debido a su naturaleza Singleton, resuelto parcheando métodos de instancia en lugar de la clase.
### Ideas para próximas iteraciones:
- Implementar un script de backfill para poblar datos históricos de F&G en registros antiguos si es necesario.
