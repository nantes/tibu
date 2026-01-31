## Event Markers on PnL Charts (Causality Visualization)

### 🎯 Objetivo
Mejorar la capacidad de análisis causal en el Dashboard. Al añadir marcadores visuales (líneas verticales) en el gráfico de correlación "Parámetros vs PnL", los operadores pueden ver instantáneamente si una re-optimización de estrategia coincidió con un cambio en la tendencia de rentabilidad (positiva o negativa). Además, se modulariza el código de gráficos para mejor mantenibilidad.

### 📝 Cambios Realizados
- `src/dashboard/charts.py`: Nuevo módulo que contiene la lógica de generación de gráficos Plotly, desacoplando la visualización de la lógica de la aplicación. Implementa `create_parameter_pnl_correlation_chart`.
- `src/dashboard/app.py`: Refactorización para utilizar `src/dashboard/charts.py`.
- `scripts/setup_dummy_dashboard_data.py`: Script de utilidad para generar datos sintéticos (trades y eventos de optimización) para pruebas de desarrollo y visualización.

### 🧪 Testing
- **Unit Tests:** `tests/dashboard/test_charts.py` verifica que el objeto Figure de Plotly se crea correctamente y contiene el número esperado de líneas verticales (shapes) correspondientes a los eventos.
- **Frontend Verification:** Verificado visualmente mediante Playwright (`verification_corr.png`) que el gráfico renderiza las líneas verticales correctamente en la interfaz de Streamlit.
- **Manual Check:** Ejecución del script de datos dummy y validación en el navegador (headless screenshot).

### ⚠️ Notas
- Requiere `plotly` (ya incluido en requirements).
- La refactorización mejora la testabilidad de los componentes visuales.

### 🔗 Relacionado con
- Technical Debt: Modularización del Dashboard (`src/dashboard/app.py` estaba creciendo demasiado).
- Roadmap: Observabilidad del sistema adaptativo.
