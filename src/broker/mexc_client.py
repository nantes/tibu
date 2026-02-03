import os
import time
import hmac
import hashlib
import json
import requests
import logging
from typing import Dict
from urllib.parse import urlencode
from src.broker.base import BaseBroker
from src.config.manager import ConfigManager

# Módulo de logging para este archivo
logger = logging.getLogger(__name__)

BASE_URL = 'https://api.mexc.com'

class MexcBroker(BaseBroker):
    """
    Implementación concreta de la interfaz de broker para el exchange MEXC.
    Utiliza una inyección directa de credenciales para máxima robustez ambiental.
    """

    def __init__(self, api_key: str = None, api_secret: str = None):
        """
        Inicializa el broker. Acepta una inyección directa de credenciales,
        recurriendo a variables de entorno solo como respaldo.
        """
        logger.debug("Initializing MexcBroker with Direct Injection logic...")
        self.api_key = api_key or os.environ.get("MEXC_API_KEY")
        self.api_secret = api_secret or os.environ.get("MEXC_API_SECRET")

        if not self.api_key or not self.api_secret:
            logger.error("MEXC_API_KEY o MEXC_SECRET_KEY no está configurada ni fue proporcionada directamente.")
            raise ValueError("Las credenciales de la API de MEXC deben estar configuradas o ser inyectadas.")
        
        self.config_manager = ConfigManager()
        logger.debug("MexcBroker initialized successfully.")

    def _sign(self, string_to_sign: str) -> str:
        """Firma una cadena de texto usando HMAC SHA256 con la clave secreta."""
        return hmac.new(
            self.api_secret.encode('utf-8'),
            string_to_sign.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

    def _get_account_info(self) -> Dict:
        """
        Recupera la información de la cuenta.
        Réplica atómica del genoma "Diente de Judas".
        """
        logger.debug("Executing atomic replica of Judas Tooth genome...")
        uri = "/api/v3/account"
        url = f"{BASE_URL}{uri}"

        timestamp = str(int(time.time() * 1000))
        params_to_sign = f"timestamp={timestamp}"
        signature = self._sign(params_to_sign)
        query_string = f"{params_to_sign}&signature={signature}"

        final_url = f"{url}?{query_string}"

        # La réplica atómica del genoma funcional incluye Content-Type.
        headers = {
            'X-MEXC-APIKEY': self.api_key,
            'Content-Type': 'application/json'
        }

        try:
            response = requests.get(final_url, headers=headers, timeout=15)
            response.raise_for_status()
            try:
                result = response.json()
                logger.debug("_get_account_info (atomic) completed successfully.")
                return result
            except json.JSONDecodeError:
                logger.warning(f"Respuesta corrupta del broker en _get_account_info: No se pudo decodificar el JSON. Respuesta: {response.text}")
                return {"error": "JSONDecodeError", "data": response.text}
        except requests.exceptions.RequestException as e:
            logger.error(f"Fallo al obtener datos de la cuenta: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Respuesta de error del servidor: {e.response.text}")
            return {"error": str(e)}

    def get_usdt_balance(self) -> float:
        """Recupera el saldo de USDT libre de la cuenta."""
        logger.debug("Executing get_usdt_balance...")
        account_info = self._get_account_info()
        logger.info(f"VERDAD DEL OCÉANO - Respuesta completa de la cuenta: {account_info}")
        if "error" in account_info:
            logger.critical("FALLO CATASTRÓFICO AL OBTENER INFO DE LA CUENTA. LA MANDÍBULA ESTÁ ROTA.")
            return 0.0
        if 'balances' not in account_info:
            logger.warning("No se pudo recuperar la información de la cuenta o los saldos para obtener el balance de USDT.")
            return 0.0

        for balance in account_info['balances']:
            if balance['asset'] == 'USDT':
                try:
                    balance_free = float(balance['free'])
                    logger.debug(f"get_usdt_balance completed successfully. Balance: {balance_free}")
                    return balance_free
                except (ValueError, KeyError):
                    logger.error("Error al convertir el saldo de USDT a float.", exc_info=True)
                    return 0.0

        logger.warning("Saldo de USDT no encontrado en la información de la cuenta.")
        return 0.0

    def get_exchange_info(self, symbol: str) -> Dict:
        """
        Recupera la información de trading del exchange para un símbolo específico.
        """
        logger.debug(f"Fetching exchange info for {symbol}...")
        uri = "/api/v3/exchangeInfo"
        url = f"{BASE_URL}{uri}"

        params = {'symbol': symbol}

        try:
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            try:
                result = response.json()
                logger.debug(f"Successfully fetched exchange info for {symbol}.")
                return result
            except json.JSONDecodeError:
                logger.warning(f"Respuesta corrupta del broker en get_exchange_info: No se pudo decodificar el JSON. Respuesta: {response.text}")
                return {"error": "JSONDecodeError", "data": response.text}
        except requests.exceptions.RequestException as e:
            logger.error(f"Fallo al obtener datos del exchange para {symbol}: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Respuesta de error del servidor: {e.response.text}")
            return {"error": str(e)}

    def _execute_order(self, params: Dict) -> Dict:
        """Función auxiliar para ejecutar órdenes POST (crear, SL/TP)."""
        uri = "/api/v3/order"
        params['timestamp'] = int(time.time() * 1000)
        params['recvWindow'] = self.config_manager.get_mexc_recv_window()

        # Para órdenes POST, todos los parámetros se codifican y se firman.
        query_string = urlencode(params)
        signature = self._sign(query_string)

        final_url = f"{BASE_URL}{uri}?{query_string}&signature={signature}"
        headers = {'X-MEXC-APIKEY': self.api_key, 'Content-Type': 'application/json'}

        try:
            response = requests.post(final_url, headers=headers, timeout=15)
            response.raise_for_status()
            try:
                response_data = response.json()
                logger.info(f"Orden colocada con éxito: {response_data}")
                return response_data
            except json.JSONDecodeError:
                logger.warning(f"Respuesta corrupta del broker en _execute_order: No se pudo decodificar el JSON. Respuesta: {response.text}")
                return {"error": "JSONDecodeError", "data": response.text}
        except requests.exceptions.RequestException as e:
            logger.error(f"Fallo al colocar la orden para {params.get('symbol')}: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Respuesta de error del servidor: {e.response.text}")
            return {"error": str(e)}

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float, price: float = None) -> Dict:
        """Coloca una orden de mercado en el exchange."""
        logger.debug("Executing place_order...")
        params = {
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': quantity
        }
        # Nota: El precio no se usa actualmente en órdenes MARKET en MEXC,
        # pero se acepta para mantener la consistencia de la interfaz.
        return self._execute_order(params)

    def place_sl_tp_order(self, symbol: str, side: str, quantity: float, stop_price: float, order_type: str) -> Dict:
        """Coloca una orden de Stop Loss o Take Profit."""
        logger.debug("Executing place_sl_tp_order...")
        params = {
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': quantity,
            'stopPrice': stop_price
        }
        return self._execute_order(params)

    def get_asset_balance(self, asset: str) -> float:
        """Recupera el saldo libre de un activo específico."""
        logger.debug(f"Fetching balance for asset: {asset}...")
        account_info = self._get_account_info()
        
        if "error" in account_info or 'balances' not in account_info:
            logger.warning(f"Could not fetch account info for {asset} balance.")
            return 0.0

        for balance in account_info['balances']:
            if balance['asset'] == asset:
                try:
                    free = float(balance['free'])
                    return free
                except (ValueError, KeyError):
                    logger.error(f"Error parsing balance for {asset}.", exc_info=True)
                    return 0.0
        return 0.0

    def close_position(self, symbol: str) -> Dict:
        """
        Cierra completamente la posición para el símbolo dado (Spot).
        Vende todo el saldo disponible del activo base.
        """
        logger.info(f"Closing position for {symbol}...")
        
        # Assume USDT pair for simplicity and extract base asset
        # e.g. BTCUSDT -> BTC
        if not symbol.endswith("USDT"):
             logger.error(f"Cannot close position for non-USDT pair {symbol} automatically yet.")
             return {"error": "Unsupported pair"}
             
        base_asset = symbol.replace("USDT", "")
        quantity = self.get_asset_balance(base_asset)
        
        if quantity <= 0:
            logger.warning(f"No balance found for {base_asset}. Cannot close.")
            return {"error": "No balance", "quantity": 0.0}
            
        logger.info(f"Flipping switch: SELLING {quantity} of {base_asset} (Symbol: {symbol})")
        
        # Place Market Sell
        return self.place_order(symbol, 'SELL', 'MARKET', quantity)