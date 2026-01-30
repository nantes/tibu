## Command Control via Chat (Telegram)

### 🎯 Objetivo
Habilitar la capacidad de controlar el bot TIBURÓN-01 en tiempo real mediante comandos de chat de Telegram, permitiendo detener la ejecución de forma segura, verificar el estado y forzar ciclos de análisis sin reiniciar el proceso. Esto cumple con el item del Roadmap "Command Control via Chat".

### 📝 Cambios Realizados
- `src/notification/telegram_bot.py`: Implementado mecanismo de **Long Polling** con `requests` y threading para recibir mensajes. Añadido filtrado de seguridad por `chat_id`.
- `src/main.py`:
    - Integrado `TelegramBot.start_polling` en el arranque.
    - Reemplazado el bucle `while True` y `time.sleep` por `while not shutdown_event.is_set()` y `wake_event.wait()`, permitiendo interrupciones inmediatas.
    - Añadido método `_handle_telegram_command` para procesar `/status`, `/stop`, `/force`, `/ping`.
- `tests/notification/test_telegram_bot_polling.py`: Nuevo test para verificar la lógica de polling y callbacks.
- `tests/test_command_control.py`: Nuevo test de integración para verificar que los comandos afectan el estado del bot (shutdown, timestamp update).
- `src/data/mexc_fetcher.py`, `src/data/macro_fetcher.py`, `src/data/whale_alert_fetcher.py`: Recreados archivos dummy necesarios para resolver dependencias de importación en los tests.

### 🧪 Testing
- Ejecutados `pytest tests/notification/test_telegram_bot_polling.py` y `pytest tests/test_command_control.py`. Todos los tests pasaron exitosamente.
- Verificado que el polling se detiene correctamente y que el bot rechaza comandos de chats no autorizados (en tests).

### ⚠️ Notas
- Requiere que el token del bot y el `chat_id` estén configurados correctamente en `.env` o `config.json` para funcionar.
- El polling usa un timeout de 30 segundos para ser eficiente con la red.

### 🔗 Relacionado con
- Roadmap: Command Control via Chat
