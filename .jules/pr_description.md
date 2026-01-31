## Logic Switch Visualization (Dashboard)

### 🎯 Objetivo
Improve observability of the "Adaptive Strategy Selection" feature by visualizing the evolution of boolean logic switches (e.g., Volatility Filter ON/OFF) in the Dashboard, separate from numeric parameters.

### 📝 Cambios Realizados
- `src/dashboard/charts.py`: Implemented `create_logic_state_heatmap` using Plotly Heatmap to visualize boolean states over time.
- `src/dashboard/app.py`: Updated logic to split parameter history into "Continuous" and "Logic" groups, displaying the new heatmap for logic switches and formatting them as ✅/❌ in the active parameters table.
- `tests/dashboard/test_charts_logic.py`: Added unit tests for the heatmap generation.

### 🧪 Testing
- Verified `create_logic_state_heatmap` with `pytest` using mock data.
- Regression tested existing charts with `tests/dashboard/test_charts.py`.

### ⚠️ Notas
- Depends on `plotly` and `pandas`.

### 🔗 Relacionado con
- Recent Fixes: Adaptive Strategy Selection (Logic Switches)
