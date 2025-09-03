import os
import time
import hmac
import hashlib
import requests
import logging
from typing import Dict
from urllib.parse import urlencode
from src.broker.base import BaseBroker

logger = logging.getLogger(__name__)

BASE_URL = 'https://api.mexc.com'

class MexcBroker(BaseBroker):
    """
    Implementación concreta de la interfaz de broker para el exchange MEXC.
    """

    def __init__(self):
        """Inicializa el broker de MEXC, cargando las credenciales de la API."""
        logger.debug("Initializing MexcBroker...")
        self.api_key = os.getenv('MEXC_API_KEY')
        self.api_secret = os.getenv('MEXC_SECRET_KEY') # Using MEXC_SECRET_KEY as per user's last script
        if not self.api_key or not self.api_secret:
            logger.error("MEXC_API_KEY o MEXC_SECRET_KEY no está configurada.")
            raise ValueError("Las credenciales de la API de MEXC deben estar configuradas en las variables de entorno.")
        logger.debug("MexcBroker initialized successfully.")

    def _sign(self, string_to_sign: str) -> str:
        """Signs a string using HMAC SHA256."""
        return hmac.new(
            self.api_secret.encode('utf-8'),
            string_to_sign.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

    def _get_account_info(self) -> Dict:
        """
        Recupera la información de la cuenta.
        Uses the "Judas Tooth" logic: signs only the timestamp.
        """
        logger.debug(f"Executing {self.__class__.__name__}._get_account_info...")
        uri = "/api/v3/account"
        url = f"{BASE_URL}{uri}"

        timestamp = str(int(time.time() * 1000))

        # Per the final instructions, only the timestamp is signed for this endpoint.
        params_to_sign = f"timestamp={timestamp}"
        signature = self._sign(params_to_sign)

        # The final query string includes all necessary parameters.
        # recvWindow is not signed, but is required by the API.
        final_query_string = f"{params_to_sign}&recvWindow=5000&signature={signature}"

        final_url = f"{url}?{final_query_string}"
        headers = {'X-MEXC-APIKEY': self.api_key}

        try:
            response = requests.get(final_url, headers=headers, timeout=15)
            response.raise_for_status()
            result = response.json()
            logger.debug(f"{self.__class__.__name__}._get_account_info completed successfully.")
            return result
        except requests.exceptions.RequestException as e:
            logger.error(f"Fallo al obtener datos de la cuenta en {self.__class__.__name__}: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Respuesta de error del servidor: {e.response.text}")
            return {"error": str(e)}

    def get_usdt_balance(self) -> float:
        """
        Recupera el saldo de USDT libre de la cuenta.
        """
        logger.debug(f"Executing {self.__class__.__name__}.get_usdt_balance...")
        account_info = self._get_account_info()
        if "error" in account_info or 'balances' not in account_info:
            logger.warning("No se pudo recuperar la información de la cuenta o los saldos para obtener el balance de USDT.")
            return 0.0

        for balance in account_info['balances']:
            if balance['asset'] == 'USDT':
                try:
                    balance_free = float(balance['free'])
                    logger.debug(f"{self.__class__.__name__}.get_usdt_balance completed successfully. Balance: {balance_free}")
                    return balance_free
                except (ValueError, KeyError):
                    logger.error("Error al convertir el saldo de USDT a float.", exc_info=True)
                    return 0.0

        logger.warning("Saldo de USDT no encontrado en la información de la cuenta.")
        logger.debug(f"{self.__class__.__name__}.get_usdt_balance completed, but no USDT balance found.")
        return 0.0

    def _execute_order(self, params: Dict) -> Dict:
        """
        Helper function to execute both standard and SL/TP orders.
        Uses urlencode for all parameters before signing.
        """
        uri = "/api/v3/order"

        params['timestamp'] = int(time.time() * 1000)
        params['recvWindow'] = 5000

        query_string = urlencode(params)
        signature = self._sign(query_string)

        final_url = f"{BASE_URL}{uri}?{query_string}&signature={signature}"

        headers = {
            'X-MEXC-APIKEY': self.api_key,
            'Content-Type': 'application/json'
        }

        try:
            response = requests.post(final_url, headers=headers, timeout=15)
            response.raise_for_status()
            response_data = response.json()
            logger.info(f"Orden colocada con éxito: {response_data}")
            return response_data
        except requests.exceptions.RequestException as e:
            logger.error(f"Fallo al colocar la orden para {params.get('symbol')} en {self.__class__.__name__}: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Respuesta de error del servidor: {e.response.text}")
            return {"error": str(e)}

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float) -> Dict:
        """
        Coloca una orden en el exchange MEXC.
        """
        logger.debug(f"Executing {self.__class__.__name__}.place_order...")
        params = {
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': quantity
        }
        return self._execute_order(params)

    def place_sl_tp_order(self, symbol: str, side: str, quantity: float, stop_price: float, order_type: str) -> Dict:
        """
        Coloca una orden de Stop Loss o Take Profit en el exchange MEXC.
        """
        logger.debug(f"Executing {self.__class__.__name__}.place_sl_tp_order...")
        params = {
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': quantity,
            'stopPrice': stop_price
        }
        return self._execute_order(params)
