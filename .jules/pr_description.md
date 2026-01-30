## feat: Add Agent Intelligence & Risk Metrics to Dashboard

### 🎯 Objetivo
Mejorar la observabilidad de las decisiones del `MetaAgent` proporcionando una interfaz visual en el Dashboard que muestre el rendimiento de cada modelo de IA (Win Rate, Max Drawdown, Score), facilitando la evaluación de su eficacia y riesgo.

### 📝 Cambios Realizados
- `src/dashboard/data.py`: Se implementó la función `get_llm_performance_metrics` que realiza una consulta SQL compleja uniendo `trade_log` y `llm_analysis_logs` para calcular métricas de rendimiento y riesgo (Drawdown).
- `src/dashboard/app.py`: Se añadió una nueva sección "Agent Intelligence" en el menú lateral. Muestra la configuración activa y gráficas comparativas de Score y Drawdown usando Plotly.
- `tests/dashboard/test_dashboard_data.py`: Se añadió un test unitario con mocking para verificar la corrección de los cálculos sin necesidad de base de datos real.

### 🧪 Testing
- Se ejecutó `python3 -m pytest tests/dashboard/test_dashboard_data.py` verificando que la lógica de cálculo de Win Rate y Drawdown es correcta.
- Se verificó que el código maneja casos de bases de datos vacías o errores de conexión de forma grácil.

### ⚠️ Notas
- Requiere que la tabla `llm_analysis_logs` esté poblada y vinculada a `trade_log` vía `session_id` para mostrar datos.

### 🔗 Relacionado con
- Technical Debt: N/A
- Roadmap: Agent Intelligence Dashboard (Observability)
