## Discord Notifications Integration

### 🎯 Objetivo
Expandir la observabilidad de TIBURÓN-01 integrando notificaciones en tiempo real a través de canales de Discord vía Webhooks, complementando el sistema existente de Telegram.

### 📝 Cambios Realizados
- `src/notification/discord_bot.py`: Implementada clase `DiscordBot` que permite enviar mensajes asíncronos a webhooks de Discord.
- `config.json`: Añadida configuración para `notifications.discord` (`enabled`, `webhook_url`).
- `src/config/manager.py`: Añadido método `get_discord_config`.
- `src/main.py`:
    - Inicialización de `DiscordBot`.
    - Implementación de `_send_notification` para centralizar el envío a múltiples canales (Telegram + Discord).
    - Actualización de llamadas de notificación en eventos críticos (Trade, Circuit Breaker, Error).
- `tests/notification/test_discord_bot.py`: Tests unitarios para validar lógica de envío, threading y reintentos.
- `tests/test_main.py`: Actualizados mocks para soportar la nueva inicialización.

### 🧪 Testing
- Ejecución de `tests/notification/test_discord_bot.py`: Verificación exitosa de mocks de `requests` y `threading`.
- Ejecución de `tests/test_main.py`: Verificación de inicialización correcta de `TiburonBot` con los nuevos componentes mockeados.

### ⚠️ Notas
- Requiere configurar `webhook_url` en `config.json` para funcionar.
- Se instalaron dependencias faltantes (`requests`, `pandas`) en el entorno y se restauraron archivos dummy (`mexc_fetcher`, `macro_fetcher`, `whale_alert_fetcher`) para asegurar la integridad de los tests.

### 🔗 Relacionado con
- Roadmap: Discord Notifications.
