import requests
import logging
import threading
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

class DiscordBot:
    """
    Controlador para enviar notificaciones a través de Webhooks de Discord.
    Extiende la capacidad de señalización del depredador.
    """

    def __init__(self, webhook_url: str, enabled: bool = True):
        self.webhook_url = webhook_url
        self.enabled = enabled

        if self.enabled and not self.webhook_url:
            logger.warning("Discord Bot está habilitado pero falta el webhook_url. Deshabilitando.")
            self.enabled = False

        if self.enabled:
            logger.info("Sistema de Notificación Discord: ACTIVO.")
        else:
            logger.info("Sistema de Notificación Discord: INACTIVO.")

    def send_message(self, message: str) -> bool:
        """
        Envía un mensaje de texto al canal configurado vía webhook.
        Utiliza un hilo separado para no bloquear el bucle principal de trading.

        Args:
            message: El mensaje a enviar.

        Returns:
            bool: True si el hilo se inició correctamente, False si está deshabilitado.
        """
        if not self.enabled:
            return False

        # Fire and forget (Non-blocking)
        thread = threading.Thread(target=self._send_payload_safe, args=(message,), daemon=True)
        thread.start()
        return True

    def _send_payload_safe(self, message: str):
        """
        Wrapper interno para manejar excepciones en el hilo.
        """
        try:
            self._send_payload(message)
        except Exception as e:
            logger.error(f"Fallo definitivo al enviar notificación Discord tras reintentos: {e}")

    @retry_with_backoff(retries=3, backoff_in_seconds=2)
    def _send_payload(self, message: str):
        """
        Método interno protegido con lógica de reintentos.
        """
        payload = {
            "content": message
        }

        try:
            response = requests.post(self.webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            logger.debug(f"Notificación Discord enviada: {message[:50]}...")
        except requests.exceptions.RequestException as e:
            logger.warning(f"Error temporal Discord ({e}). Reintentando...")
            raise
