import requests
import logging
import threading
import json
import time
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

class TelegramBot:
    """
    Controlador para enviar notificaciones a través de la API de Telegram.
    Actúa como el sistema de señalización externa del depredador.
    Ahora soporta comunicación bidireccional (Polling).
    """

    def __init__(self, token: str, chat_id: str, enabled: bool = True):
        self.token = token
        self.chat_id = chat_id
        self.enabled = enabled
        self._polling_active = False
        self.command_handler = None

        if self.enabled and not (self.token and self.chat_id):
            logger.warning("Telegram Bot está habilitado pero faltan credenciales (token o chat_id). Deshabilitando.")
            self.enabled = False

        if self.enabled:
            logger.info("Sistema de Notificación Telegram: ACTIVO.")
        else:
            logger.info("Sistema de Notificación Telegram: INACTIVO.")

    def send_message(self, message: str) -> bool:
        """
        Envía un mensaje de texto al chat configurado.
        Utiliza un hilo separado para no bloquear el bucle principal de trading.

        Args:
            message: El mensaje a enviar.

        Returns:
            bool: True si el hilo se inició correctamente, False si está deshabilitado.
        """
        if not self.enabled:
            return False

        # Fire and forget (Non-blocking)
        # Daemon=True asegura que el hilo no impida que el programa termine si se cierra
        thread = threading.Thread(target=self._send_payload_safe, args=(message,), daemon=True)
        thread.start()
        return True

    def _send_payload_safe(self, message: str):
        """
        Wrapper interno para manejar excepciones en el hilo.
        Captura fallos finales tras los reintentos del decorador.
        """
        try:
            self._send_payload(message)
        except Exception as e:
            logger.error(f"Fallo definitivo al enviar notificación Telegram tras reintentos: {e}")

    @retry_with_backoff(retries=3, backoff_in_seconds=2)
    def _send_payload(self, message: str):
        """
        Método interno protegido con lógica de reintentos.
        Lanza excepciones para activar el decorador.
        """
        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": message,
            "parse_mode": "Markdown"
        }

        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            logger.debug(f"Notificación Telegram enviada: {message[:50]}...")
        except requests.exceptions.RequestException as e:
            logger.warning(f"Error temporal Telegram ({e}). Reintentando...")
            raise

    def start_polling(self, command_handler):
        """
        Inicia el polling de comandos en un hilo secundario.
        Args:
            command_handler: Función callback(command, args, chat_id)
        """
        if not self.enabled:
            logger.warning("Cannot start polling: Telegram Bot disabled.")
            return

        self.command_handler = command_handler
        self._polling_active = True
        thread = threading.Thread(target=self._poll_loop, daemon=True)
        thread.start()
        logger.info("Telegram Polling Started (Background Thread).")

    def stop_polling(self):
        """Detiene el ciclo de polling."""
        if self._polling_active:
            self._polling_active = False
            logger.info("Stopping Telegram Polling...")

    def _poll_loop(self):
        """Ciclo principal de Long Polling."""
        offset = 0
        url = f"https://api.telegram.org/bot{self.token}/getUpdates"

        while self._polling_active:
            try:
                # Long polling timeout set to 30s. Request timeout slightly higher.
                params = {"offset": offset, "timeout": 30}
                response = requests.get(url, params=params, timeout=40)

                if response.status_code == 200:
                    data = response.json()
                    if data.get("ok"):
                        for result in data.get("result", []):
                            update_id = result.get("update_id")
                            offset = update_id + 1

                            # Process message
                            message = result.get("message", {})
                            text = message.get("text", "")
                            chat_id = str(message.get("chat", {}).get("id"))

                            # Security check: Only accept commands from the configured admin chat_id
                            # But wait, self.chat_id is where we SEND notifications.
                            # Usually admin sends commands from same chat.
                            if self.chat_id and chat_id != str(self.chat_id):
                                logger.warning(f"Ignored command from unauthorized chat_id: {chat_id}")
                                continue

                            if text.startswith("/"):
                                parts = text.split()
                                command = parts[0]
                                args = parts[1:]

                                logger.info(f"Command received: {command} args={args}")
                                if self.command_handler:
                                    self.command_handler(command, args, chat_id)
                else:
                    logger.warning(f"Telegram polling returned status {response.status_code}")
                    time.sleep(5)

            except requests.exceptions.ReadTimeout:
                # Normal for long polling, just loop again
                continue
            except requests.exceptions.RequestException as e:
                logger.warning(f"Polling connection error: {e}. Sleeping 5s.")
                time.sleep(5)
            except Exception as e:
                logger.error(f"Unexpected polling error: {e}", exc_info=True)
                time.sleep(5)
