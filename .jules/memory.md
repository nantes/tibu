# Memoria de Iteraciones

## Última Iteración: 2025-05-20 (6)
### Tarea elegida: Mutation Rate Visualization (Dashboard)
### Razón de elección: Improvement idea from previous iteration to complete the observability of the Adaptive Mutation Rate feature.
### Cambios realizados:
- `src/learning/parameter_optimizer.py`: Updated `optimize` to return a `metrics` dict containing `final_mutation_rate`.
- `src/learning/meta_agent.py`: Updated `optimize_strategy_parameters` to unpack metrics and inject `_final_mutation_rate` into saved parameters.
- `src/dashboard/charts.py`: Added `create_mutation_rate_chart`.
- `src/dashboard/app.py`: Added logic to display the mutation rate chart in the "Strategy Parameter Evolution" section.
- `tests/learning/test_parameter_optimizer.py` & `tests/test_meta_agent.py`: Updated tests to reflect API changes.
### Problemas encontrados:
- None.
### Ideas para próximas iteraciones:
- Further enhance the Genetic Algorithm by visualizing Population Diversity (fitness std dev) history if needed.

---

## Iteración: 2025-05-20 (5)
### Tarea elegida: Adaptive Mutation Rate (Genetic Algorithm)
### Razón de elección: Improvement to prevent premature convergence in the Genetic Algorithm by dynamically adjusting mutation rate based on population diversity.
### Cambios realizados:
- `src/learning/parameter_optimizer.py`: Implemented `min_mutation_rate`, `max_mutation_rate`, and adaptive logic in `optimize` loop (using std dev of fitness).
- `tests/learning/test_parameter_optimizer.py`: Added `test_adaptive_mutation` to verify mutation rate increases when diversity is low and decreases when high.
### Problemas encontrados:
- `ModuleNotFoundError` for pandas during test execution. Resolved by installing dependencies.
- `ImportError` when running pytest directly. Resolved by running `python -m pytest`.
### Ideas para próximas iteraciones:
- Visualize mutation rate evolution in the dashboard (requires logging it to DB).

---

## Iteración: 2025-05-20 (4)
### Tarea elegida: Categorical Parameter Visualization (Dashboard)
### Razón de elección: Improvement idea from previous iteration to visualize LLM personalities (`risk_analyst_style`), completing the observability of the new Adaptive Strategy features.
### Cambios realizados:
- `src/dashboard/charts.py`: Added `create_categorical_scatter_chart` to visualize string parameter evolution using step lines.
- `src/dashboard/app.py`: Updated "Strategy Parameter Evolution" section to automatically detect and graph categorical parameters.
- `tests/dashboard/test_charts.py`: Verified existing charts pass.
- Verified new chart logic via temporary test script.
### Problemas encontrados:
- Verification script initially failed due to importing from `src` without `PYTHONPATH` set. Resolved by running with `PYTHONPATH=.`.
- `ModuleNotFoundError` for pandas/plotly. Resolved by installing dependencies.
### Ideas para próximas iteraciones:
- None currently.

---

## Iteración: 2025-05-20 (3)
### Tarea elegida: Prompt Optimization (LLM)
### Razón de elección: Roadmap item to allow the Meta-Agent to evolve the personality and risk tolerance of its LLM analysts using the existing genetic algorithm.
### Cambios realizados:
- `src/config/prompts.json`: Added prompt variations (`risk_analyst_paranoid`, `risk_analyst_rational`, etc.).
- `src/learning/parameter_optimizer.py`: Updated to support categorical parameters (string lists) in `param_ranges`, `_initialize_population`, and `_mutate`. Added prompt styles to search space.
- `src/signals/llm_analysis.py`: Updated `LLMAnalyzer` to select prompt keys dynamically based on optimized parameters.
- `tests/learning/test_parameter_optimizer.py`: Added `test_categorical_parameters` to verify the new optimizer capability.
- `tests/signals/test_adaptive_prompts.py`: Created new test suite to verify prompt selection logic.
### Problemas encontrados:
- Missing `pandas` and `requests` modules during test execution. Resolved by installing dependencies from `requirements.txt`.
- `pytest` import errors due to missing `PYTHONPATH` or environment mismatch. Resolved by running `python -m pytest` and setting `PYTHONPATH`.
### Ideas para próximas iteraciones:
- Visualize the selected "Personality" in the Dashboard (currently hidden in params JSON).

---

## Iteración: 2025-05-20 (2)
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
- Visualize these boolean parameters in the Dashboard (currently hidden in `parameters_json`).
- Implement "Prompt Optimization" as noted in the updated Roadmap.
