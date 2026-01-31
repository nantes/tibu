
## Última Iteración: 2026-02-01
### Tarea elegida: Strategy Stability Alerts (Dashboard)
### Razón de elección: Mejora sugerida en memoria para aumentar la observabilidad de la estabilidad de la estrategia y alertar proactivamente sobre riesgos.
### Cambios realizados:
- `src/dashboard/utils.py`: Nueva función `check_stability_and_alert` para encapsular la lógica de alerta.
- `src/dashboard/app.py`: Integración de la alerta en la página "Agent Intelligence".
- `tests/dashboard/test_dashboard_alerts.py`: Tests unitarios para la lógica de alerta.
### Problemas encontrados:
- Dificultad para instalar todas las dependencias (`pytest`) en el entorno de ejecución de tests. Se solucionó instalando `requirements.txt`.
- Para la verificación visual (frontend) sin interacción manual, se inyectaron temporalmente datos falsos en `app.py` y se verificó con un script de Playwright.
### Ideas para próximas iteraciones:
- Permitir configurar el umbral de alerta desde el propio Dashboard.
- Enviar notificaciones de Telegram/Discord cuando la estabilidad caiga, no solo visualización en Dashboard.
