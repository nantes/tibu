## Parameter vs PnL Correlation (Observability)

### 🎯 Objetivo
Mejorar la capacidad de análisis del sistema adaptativo permitiendo visualizar la correlación entre los cambios en los parámetros de la estrategia (realizados por el Meta-Agent) y el rendimiento real del bot (PnL Acumulado). Esto ayuda a responder la pregunta: "¿El último ajuste de parámetros mejoró o empeoró nuestra rentabilidad?".

### 📝 Cambios Realizados
- `src/dashboard/data.py`: Implementada `get_cumulative_pnl_history`, que calcula la curva de equidad y PnL acumulado a partir del `trade_log`.
- `src/dashboard/app.py`: Actualizada la sección "Strategy Parameter Evolution" para incluir un gráfico de doble eje (Dual Axis) usando Plotly Graph Objects.
    - **Eje Izquierdo:** Evolución del parámetro seleccionado (ej. RSI Length).
    - **Eje Derecho:** PnL Acumulado global.
- `tests/dashboard/test_pnl_correlation.py`: Test de integración para asegurar que el cálculo de PnL maneja correctamente trades ganadores, perdedores y valores por defecto.

### 🧪 Testing
- **Unit/Integration:** `pytest tests/dashboard/test_pnl_correlation.py` pasó exitosamente.
- **Frontend Verification:** Se generó una base de datos con datos simulados y se verificó visualmente (screenshot) que el gráfico de doble eje se renderiza correctamente, mostrando la correlación entre el cambio de parámetros y la tendencia del PnL.

### ⚠️ Notas
- Requiere que la tabla `trade_log` tenga datos con timestamps válidos para generar la curva.

### 🔗 Relacionado con
- Technical Debt: N/A
- Roadmap: Observabilidad del Meta-Learning.
