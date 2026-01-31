## Dashboard Stability Alerts

### 🎯 Objetivo
Mejorar la observabilidad del sistema alertando proactivamente al operador cuando la estabilidad de la estrategia (calculada por el optimizador genético) cae por debajo de niveles seguros. Esto facilita la toma de decisiones sobre cuándo re-optimizar.

### 📝 Cambios Realizados
- `src/dashboard/utils.py`: Creada nueva función `check_stability_and_alert` que evalúa un DataFrame de parámetros optimizados y genera una alerta de Streamlit si el score es < 0.5.
- `src/dashboard/app.py`: Integrada la llamada a `check_stability_and_alert` en la sección "Agent Intelligence".
- `tests/dashboard/test_dashboard_alerts.py`: Añadidos tests unitarios que mockean Streamlit para verificar la lógica de la alerta.

### 🧪 Testing
- **Unit Testing:** Se ejecutó `python tests/dashboard/test_dashboard_alerts.py` pasando exitosamente todos los casos (alerta activada, alerta silenciada, dataframe vacío).
- **Manual Verification (Frontend):** Se modificó temporalmente `app.py` para inyectar datos falsos de baja estabilidad y se verificó visualmente mediante script de Playwright (`verification/verify_alert.py`) que la alerta aparece correctamente en el navegador.

### ⚠️ Notas
- No hay cambios rompedores.
- Requiere que `requirements.txt` tenga `streamlit` y `pandas` (ya existentes).

### 🔗 Relacionado con
- Technical Debt: Mejora de observabilidad.
- Roadmap: N/A
