# Memoria de Iteraciones

## Última Iteración: 2026-02-06
### Tarea elegida: Legacy Data Fetcher Refactoring
### Razón de elección: Se identificó una deuda técnica en `AGENTS.md` relacionada con pruebas de fetchers de datos obsoletos. Se descubrió que `src/data_fetcher.py` tenía un nombre ambiguo y su test `tests/test_data_fetcher.py` también, a pesar de que la funcionalidad (Santiment) seguía siendo relevante.
### Cambios realizados:
- `src/data_fetcher.py`: Renombrado a `src/data/santiment_fetcher.py` para mayor claridad y consistencia con la estructura de directorios.
- `tests/test_data_fetcher.py`: Renombrado a `tests/data/test_santiment_fetcher.py` y actualizado para importar desde la nueva ubicación.
- `src/main.py`: Actualizadas las importaciones para referenciar `src.data.santiment_fetcher`.
- `tests/data/test_santiment_fetcher.py`: Actualizados los `patch` para apuntar al nuevo módulo.
### Problemas encontrados:
- Al ejecutar los tests, faltaba la dependencia `sanpy` en el entorno. Se solucionó instalando las dependencias desde `requirements.txt`.
- El test original tenía una dependencia implícita en la ubicación del módulo que requirió actualizar todos los `patch`.
### Ideas para próximas iteraciones:
- Implementar "Adaptive Strategy Selection" (Roadmap).

---
# Memoria de Iteraciones

## Última Iteración: 2026-02-06
### Tarea elegida: Legacy Test Cleanup (TiburonBot & Circuit Breaker)
### Razón de elección: Resolver la deuda técnica marcada en AGENTS.md. `test_main.py` era muy básico y no cubría el bucle principal, y `test_circuit_breaker.py` fallaba por timeouts debido a un mocking incorrecto.
### Cambios realizados:
- `tests/test_main.py`: Reescrito completamente para usar `unittest.mock` de forma exhaustiva, cubriendo inicialización, ciclos ligeros, ciclos de análisis completos (señales, broker), salud sensorial y comandos.
- `tests/test_circuit_breaker.py`: Corregido el timeout usando `side_effect` en `wake_event.wait`.
- `src/main.py`: Corregido bug `OverflowError` en el logging del heartbeat cuando el ciclo ligero está desactivado (tiempo infinito).
### Problemas encontrados:
- `test_circuit_breaker.py` fallaba con timeout porque el mock de `time.sleep` no afectaba a `wake_event.wait`. Se solucionó mockeando `wake_event.wait`.
- `tests/test_main.py` falló inicialmente porque el mock del Broker no devolvía un `orderId` válido, impidiendo la llamada a SL/TP. Se corrigió configurando el valor de retorno del mock.
- `OverflowError` en `src/main.py` descubierto por los tests al usar tiempos infinitos mockeados.
### Ideas para próximas iteraciones:
- Revisar `tests/test_data_fetcher.py` y otros tests de datos para asegurar que reflejan la migración a MEXC.

---
# Memoria de Iteraciones

## Última Iteración: 2026-01-30
### Tarea elegida: Backtest Unit Tests
### Razón de elección: Resolver la deuda técnica prioritaria marcada en la iteración anterior para asegurar la estabilidad del motor de backtest antes de construir nuevas features sobre él.
### Cambios realizados:
- `tests/backtesting/test_engine.py`: Creado test suite para `BacktestEngine` y `BacktestConfigManager`.
- `src/strategies/confluence.py`: Corregido bug `AttributeError` al acceder a configuración de sentimiento, descubierto por los nuevos tests.
- `tests/learning/test_optimizer.py`: Eliminado (obsoleto).
- `tests/test_system_integrity.py`: Eliminado (obsoleto).
### Problemas encontrados:
- Los tests revelaron que `ConfluenceStrategy` intentaba usar `ConfigManager().get_config_value()`, método que no existe (es privado `_get_config_value`). Se corrigió usando el getter público `get_sentiment_config()`.
- Se encontraron tests rotos que referenciaban módulos eliminados (`src.learning.optimizer`). Se procedió a eliminarlos.
### Ideas para próximas iteraciones:
- Continuar con la limpieza de tests legacy (`test_main.py` timeouts).
- Implementar "Adaptive Strategy Selection".

---
# Memoria de Iteraciones

## Última Iteración: 2025-05-27
### Tarea elegida: Backtest Engine Modularization
### Razón de elección: El script de backtest (`shark_tank/run_backtest.py`) dependía de módulos eliminados (`src.learning.optimizer`) y no permitía ejecución programática. Era necesario refactorizarlo para habilitar la futura optimización de estrategias adaptativas.
### Cambios realizados:
- `src/backtesting/engine.py`: Se creó el módulo `BacktestEngine` encapsulando la lógica de simulación.
- `src/backtesting/engine.py`: Se implementó `BacktestConfigManager` para permitir inyección de parámetros (ej. `db_path` temporal, overrides de estrategia).
- `shark_tank/run_backtest.py`: Se refactorizó para usar el nuevo motor.
### Problemas encontrados:
- Falta de dependencias (`pandas`, `pandas_ta`, etc.) en el entorno, resuelto instalando `requirements.txt`.
- Referencias rotas a `src.learning.optimizer`, resuelto integrando `MetaAgent` con configuración condicional.
### Ideas para próximas iteraciones:
- Implementar "Adaptive Strategy Selection" integrando `BacktestEngine` en `MetaAgent.optimize_strategy` para evolucionar parámetros de indicadores (`rsi_len`) además de pesos.
- Añadir pruebas unitarias completas para `src/backtesting/`.

---
# Memoria de Iteraciones

## Última Iteración: 2025-05-26
### Tarea elegida: Synchronize Genetic Optimizer with Live Strategy Config
### Razón de elección: Se detectó una discrepancia crítica entre los valores hardcoded en `GeneticOptimizer` (umbral 0.7) y la configuración real (umbral 0.1), lo que invalidaba la optimización de la estrategia.
### Cambios realizados:
- `src/learning/genetic.py`: Se refactorizó para aceptar `confluence_threshold` y `fng_aggression_factor` en el constructor y usarlos en `_calculate_fitness`.
- `src/learning/meta_agent.py`: Se actualizó `optimize_strategy` para obtener estos parámetros de `ConfigManager` y pasarlos al optimizador.
- `tests/test_meta_agent.py`: Se actualizó `test_optimize_strategy_updates_weights` para verificar la correcta inyección de parámetros.
### Problemas encontrados:
- Falta de dependencias (`pandas`, `pytest`) en el entorno, resuelto instalando `requirements.txt`.
### Ideas para próximas iteraciones:
- Implementar optimización de parámetros de indicadores (ej. `rsi_len`) además de pesos, ahora que el optimizador está sincronizado.

---
# Memoria de Iteraciones

## Última Iteración: 2026-01-30
### Tarea elegida: Adaptive Strategy Selection (Meta-Agent Integration)
### Razón de elección: Completar la visión del Meta-Agent como gestor centralizado, integrando la optimización de pesos que estaba aislada en un script separado.
### Cambios realizados:
- `src/learning/meta_agent.py`: Se implementó el método `optimize_strategy` integrando la lógica de algoritmos genéticos.
- `src/main.py`: Se actualizó para usar `meta_agent.optimize_strategy()` y se eliminó la dependencia de `optimizer.py`.
- `src/learning/optimizer.py`: Eliminado.
- `tests/test_meta_agent.py`: Se añadieron pruebas unitarias para `optimize_strategy` mockeando `GeneticOptimizer` y `sqlite3`.
### Problemas encontrados:
- Falta de dependencias en el entorno (`pandas`, `pytest`, etc.), resuelto instalando `requirements.txt`.
- Error de esquema en el test (`market_regime` column missing), resuelto actualizando `setUp`.
### Ideas para próximas iteraciones:
- Implementar optimización de *parámetros* de indicadores (ej. `rsi_len`) además de pesos, aunque requiere un motor de backtest más rápido.

---
# Memoria de Iteraciones

## Última Iteración: 2024-05-25
### Tarea elegida: Agent Intelligence Dashboard (Observability)
### Razón de elección: Mejorar la observabilidad del sistema mostrando las métricas que el Meta-Agent utiliza (Score, Drawdown) para tomar decisiones, facilitando la auditoría y depuración.
### Cambios realizados:
- `src/dashboard/data.py`: Se implementó `get_llm_performance_metrics` para calcular estadísticas por agente (Role/Provider/Model) incluyendo Win Rate, Max Drawdown y Risk-Adjusted Score.
- `src/dashboard/app.py`: Se añadió la página "Agent Intelligence" con tablas y gráficos de rendimiento.
- `tests/dashboard/test_dashboard_data.py`: Se creó un test unitario para verificar la lógica de cálculo de métricas.
### Problemas encontrados:
- El entorno de pruebas `pytest` fallaba al importar `pandas` aunque estaba instalado. Se resolvió usando `python3 -m pytest` para asegurar el uso del intérprete correcto.
### Ideas para próximas iteraciones:
- Implementar "Adaptive Strategy Selection" (Roadmap).
- Añadir filtros de fecha dinámicos en el Dashboard.

---
# Memoria de Iteraciones

## Última Iteración: 2024-05-24
### Tarea elegida: Meta-Agent Risk Scoring (Drawdown Penalty)
### Razón de elección: Incorporar la métrica de Drawdown (calculada en la iteración anterior) en la fórmula de puntuación del Meta-Agent para priorizar modelos más seguros.
### Cambios realizados:
- `src/learning/meta_agent.py`: Se actualizó `evaluate_performance` para incluir un factor de riesgo (`1 + max_drawdown`) en el cálculo del `score`. Se actualizó `optimize_roles` para usar `score` en lugar de `win_rate` para decidir promociones.
- `tests/test_meta_agent.py`: Se añadió `test_optimize_roles_prefers_lower_drawdown` para verificar que se prefiere un modelo con menor drawdown incluso si tiene un win rate ligeramente inferior.
### Problemas encontrados:
- Falta de dependencias (`pandas`, etc.) en el entorno de pruebas, resuelto instalando `requirements.txt`.
### Ideas para próximas iteraciones:
- Visualizar el Drawdown y el Score ajustado por riesgo en el Dashboard.
- Implementar "Adaptive Strategy Selection" sugerido en el Roadmap.

---
# Memoria de Iteraciones

## Última Iteración: 2024-05-23
### Tarea elegida: Meta-Agent Risk Metrics (Drawdown)
### Razón de elección: Mejorar la evaluación de los agentes del Meta-Agent incluyendo métricas de riesgo (Drawdown) además del Win Rate, tal como se sugirió en la memoria anterior.
### Cambios realizados:
- `src/database/manager.py`: Se añadieron las columnas `exit_price` y `pnl_percent` a `trade_log` y a la lógica de migración.
- `src/trade_recorder/recorder.py`: Se actualizó `update_trade_outcome` para persistir `exit_price` y `pnl_percent`.
- `src/broker/position_manager.py`: Se actualizó `check_and_update_trades` para calcular el PnL realizado y pasarlo al recorder.
- `src/learning/meta_agent.py`: Se implementó el cálculo de Max Drawdown en `evaluate_performance` con lógica de fallback para datos históricos.
- `tests/test_meta_agent.py`: Se añadió un test para verificar el cálculo de Drawdown.
### Problemas encontrados:
- Falta de `pandas` y otras dependencias en el entorno de pruebas, resuelto instalando `requirements.txt`.
- Error de importación de `timedelta` en el test, corregido.
### Ideas para próximas iteraciones:
- Incorporar el Max Drawdown en la fórmula de puntuación (`score`) del Meta-Agent para penalizar modelos con alto riesgo.
- Visualizar el Drawdown en el Dashboard.

---
# Memoria de Iteraciones

## Última Iteración: 2024-05-23
### Tarea elegida: Meta-Agent Optimization (Provider Awareness & Scoring)
### Razón de elección: Se identificó un bug lógico en `MetaAgent` donde no se consideraba el cambio de proveedor si el nombre del modelo era el mismo. Además, se buscó mejorar la estabilidad del sistema favoreciendo modelos con más historial.
### Cambios realizados:
- `src/learning/meta_agent.py`: Se corrigió la lógica de comparación en `optimize_roles` para incluir el proveedor. Se implementó un "Robustness Score" en `evaluate_performance`.
- `tests/test_meta_agent.py`: Se añadió un test case `test_optimize_roles_switches_provider_same_model_name`.
### Problemas encontrados:
- El entorno de pruebas carecía de dependencias (`pandas`, `pandas_ta`, etc.). Se resolvieron instalando requirements.
### Ideas para próximas iteraciones:
- Implementar métricas de riesgo (Drawdown) en la evaluación de agentes del Meta-Agent, no solo Win Rate.
