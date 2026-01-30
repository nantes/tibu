## Telegram Notifications Integration

### 🎯 Objetivo
Mejorar la observabilidad del sistema TIBURÓN-01 permitiendo que el bot envíe notificaciones en tiempo real a Telegram sobre eventos críticos como ejecución de operaciones, activación del Circuit Breaker y errores fatales. Esto permite al operador humano reaccionar rápidamente sin monitorizar constantemente los logs.

### 📝 Cambios Realizados
- `config.json`: Añadida configuración para Telegram (token, chat_id, enabled).
- `src/config/manager.py`: Actualizado `ConfigManager` para leer la nueva configuración.
- `src/notification/telegram_bot.py`: Implementado módulo de notificaciones con:
    - Uso de `threading` para envío no bloqueante (async fire-and-forget).
    - Decorador `retry_with_backoff` para robustez ante fallos de red.
    - Manejo seguro de excepciones para no afectar el bucle principal.
- `src/main.py`: Integrado el sistema de notificaciones en el ciclo de vida del bot:
    - Notificación tras ejecución de trade (Real y Paper).
    - Notificación al activarse el Circuit Breaker.
    - Notificación al capturar excepciones críticas.
- `tests/notification/test_telegram_bot.py`: Tests unitarios para validar lógica de reintentos y threading.

### 🧪 Testing
- Se ejecutaron tests unitarios `tests/notification/test_telegram_bot.py` pasando exitosamente.
- Se verificó que `tests/test_main.py` pasa exitosamente, asegurando que la integración no rompe la inicialización del bot.
- Se restauraron módulos dummy faltantes (`mexc_fetcher`, `macro_fetcher`, `whale_alert_fetcher`) para permitir la ejecución de la suite de pruebas.

### ⚠️ Notas
- Requiere configurar `bot_token` y `chat_id` en `config.json` para funcionar. Por defecto está deshabilitado (`enabled: false`).
- Dependencia `requests` ya existía en el proyecto.

### 🔗 Relacionado con
- Roadmap: External Notifications (Telegram/Discord).
