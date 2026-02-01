## Feature: Visualize Categorical Parameter Evolution (Personalities)

### 🎯 Objetivo
Visualizar la evolución de parámetros categóricos (strings) en el Dashboard, específicamente para rastrear los cambios en la "personalidad" de los agentes LLM (`risk_analyst_style`, `growth_analyst_style`) a medida que el Meta-Agente los optimiza.

### 📝 Cambios Realizados
- `src/dashboard/charts.py`: Añadida función `create_categorical_scatter_chart` que genera gráficos de dispersión con líneas escalonadas para visualizar cambios de estado en variables no numéricas.
- `src/dashboard/app.py`: Actualizada la sección "Strategy Parameter Evolution" para detectar y graficar automáticamente cualquier columna categórica en el historial de parámetros que no sea metadata o interruptor lógico.

### 🧪 Testing
- Se creó `tests/dashboard/test_categorical_chart_repro.py` para verificar que la función de gráfico genera un objeto `go.Figure` válido con los datos correctos.
- Se ejecutaron los tests existentes `tests/dashboard/test_charts.py` para asegurar que no hubo regresiones.

### ⚠️ Notas
- Requiere `plotly` (ya incluido).

### 🔗 Relacionado con
- Roadmap: Mejora de Observabilidad (Visualize selected Personality).
