import requests
import logging
import threading
import json
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

class TelegramBot:
    """
    Controlador para enviar notificaciones a través de la API de Telegram.
    Actúa como el sistema de señalización externa del depredador.
    """

    def __init__(self, token: str, chat_id: str, enabled: bool = True):
        self.token = token
        self.chat_id = chat_id
        self.enabled = enabled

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
