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
