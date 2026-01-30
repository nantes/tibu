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

---
