# Memoria de Iteraciones

## Última Iteración: 2025-05-20 (2)
### Tarea elegida: Logic Switch Visualization (Dashboard)
### Razón de elección: Completar la observabilidad de la funcionalidad anterior (Adaptive Strategy Logic Switches) para facilitar la auditoría.
### Cambios realizados:
- `src/dashboard/charts.py`: Added `create_logic_state_heatmap` using `px.imshow`.
- `src/dashboard/app.py`: Updated to use the new heatmap for boolean params and format them as emojis in the table.
- `tests/dashboard/test_charts_logic.py`: Added unit tests for the new chart function.
### Problemas encontrados:
- Missing `pytest` and `plotly` dependencies in the environment (resolved by installing from requirements.txt).
### Ideas para próximas iteraciones:
- Implement "Prompt Optimization" (Roadmap).

---

## Iteración: 2025-05-20 (1)
### Tarea elegida: Adaptive Strategy Selection (Logic)
### Razón de elección: Roadmap item to allow the Meta-Agent to suggest changes in decision logic, increasing adaptability.
### Cambios realizados:
- `src/strategies/confluence.py`: Updated `__init__` to accept `**kwargs` and `analyze` to use boolean flags for logic blocks.
- `src/learning/parameter_optimizer.py`: Added logic switch parameters to the genetic optimizer search space.
- `tests/strategies/test_adaptive_logic.py`: Added reproduction/regression test for the new logic switches.
### Problemas encontrados:
- Initial plan lacked specificity on which logic blocks to wrap. Resolved by re-reading code and listing them explicitly.
- `ModuleNotFoundError` during verification due to missing PYTHONPATH and dependencies. Resolved by installing requirements and setting PYTHONPATH.
### Ideas para próximas iteraciones:
- Visualize these boolean parameters in the Dashboard (currently they are hidden in `parameters_json`).
- Implement "Prompt Optimization" as noted in the updated Roadmap.
