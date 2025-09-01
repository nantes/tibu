import os
import time
import hmac
import hashlib
import requests
import logging
from typing import Dict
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
        self.api_secret = os.getenv('MEXC_API_SECRET')
        if not self.api_key or not self.api_secret:
            logger.error("MEXC_API_KEY o MEXC_API_SECRET no está configurada.")
            raise ValueError("Las credenciales de la API de MEXC deben estar configuradas en las variables de entorno.")
        logger.debug("MexcBroker initialized successfully.")

    def _generate_signature(self, params: Dict) -> Dict:
        """
        Generates a signature for a request and adds it to the params dict.
        MEXC requires the query string to be built from parameters in the order
        they were added, not alphabetically sorted.
        """
        # Add timestamp and recvWindow.
        params['timestamp'] = int(time.time() * 1000)
        params['recvWindow'] = 5000

        # Build the query string without sorting.
        query_string = '&'.join([f"{key}={value}" for key, value in params.items()])

        signature = hmac.new(self.api_secret.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()

        # Add signature to the original params dict to be sent with the request
        params['signature'] = signature

        logger.debug(f"Generated signature for MEXC request. QueryString: '{query_string}', Signature: '{signature}'")

        return params

    def _get_account_info(self) -> Dict:
        """
        Recupera la información de la cuenta, incluyendo los saldos de activos.
        :return: Un diccionario que contiene la respuesta de la API.
        """
        logger.debug(f"Executing {self.__class__.__name__}._get_account_info...")
        endpoint = "/api/v3/account"
        url = BASE_URL + endpoint

        params = self._generate_signature({})
        headers = {'X-MEXC-APIKEY': self.api_key}

        try:
            response = requests.get(url, headers=headers, params=params, timeout=15)
            response.raise_for_status()
            result = response.json()
            logger.debug(f"{self.__class__.__name__}._get_account_info completed successfully.")
            return result
        except requests.exceptions.RequestException as e:
            logger.error(f"Fallo al obtener datos de la cuenta en {self.__class__.__name__}: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Respuesta de error del servidor: {e.response.json()}")
            return {"error": str(e)}

    def get_usdt_balance(self) -> float:
        """
        Recupera el saldo de USDT libre de la cuenta.
        :return: El saldo de USDT disponible como un float, o 0.0 si no se encuentra o hay un error.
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

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float) -> Dict:
        """
        Coloca una orden en el exchange MEXC.

        :param symbol: El símbolo de trading (ej. 'BTCUSDT').
        :param side: 'BUY' o 'SELL'.
        :param order_type: 'MARKET' o 'LIMIT'.
        :param quantity: La cantidad a operar.
        :return: Un diccionario con la respuesta de la API.
        """
        logger.debug(f"Executing {self.__class__.__name__}.place_order...")
        endpoint = "/api/v3/order"
        url = BASE_URL + endpoint

        params = {
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': quantity,
        }

        signed_params = self._generate_signature(params)

        headers = {
            'X-MEXC-APIKEY': self.api_key,
            'Content-Type': 'application/json'
        }

        try:
            logger.info(f"Colocando orden {side} {order_type} para {quantity} {symbol}...")
            # Per MEXC documentation, for POST /api/v3/order, parameters are sent in the query string.
            response = requests.post(url, headers=headers, params=signed_params, timeout=15)
            response.raise_for_status()
            response_data = response.json()
            logger.info(f"Orden colocada con éxito: {response_data}")
            logger.debug(f"{self.__class__.__name__}.place_order completed successfully.")
            return response_data
        except Exception as e:
            logger.error(f"Fallo al colocar la orden para {symbol} en {self.__class__.__name__}: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Respuesta de error del servidor: {e.response.json()}")
            return {"error": str(e)}

    def place_sl_tp_order(self, symbol: str, side: str, quantity: float, stop_price: float, order_type: str) -> Dict:
        """
        Coloca una orden de Stop Loss o Take Profit en el exchange MEXC.

        :param symbol: El símbolo de trading (ej. 'BTCUSDT').
        :param side: 'BUY' o 'SELL'.
        :param quantity: La cantidad a operar.
        :param stop_price: El precio al que se debe activar la orden.
        :param order_type: 'STOP_LOSS_MARKET' o 'TAKE_PROFIT_MARKET'.
        :return: Un diccionario con la respuesta de la API.
        """
        logger.debug(f"Executing {self.__class__.__name__}.place_sl_tp_order...")
        endpoint = "/api/v3/order"
        url = BASE_URL + endpoint

        params = {
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': quantity,
            'stopPrice': stop_price,
        }

        signed_params = self._generate_signature(params)

        headers = {
            'X-MEXC-APIKEY': self.api_key,
            'Content-Type': 'application/json'
        }

        try:
            logger.info(f"Colocando orden {order_type} para {quantity} {symbol} en {stop_price}...")
            response = requests.post(url, headers=headers, params=signed_params, timeout=15)
            response.raise_for_status()
            response_data = response.json()
            logger.info(f"Orden colocada con éxito: {response_data}")
            logger.debug(f"{self.__class__.__name__}.place_sl_tp_order completed successfully.")
            return response_data
        except Exception as e:
            logger.error(f"Fallo al colocar la orden {order_type} para {symbol} en {self.__class__.__name__}: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Respuesta de error del servidor: {e.response.json()}")
            return {"error": str(e)}
