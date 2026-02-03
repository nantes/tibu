import os
import time
import hmac
import hashlib
import json
import requests
import logging
from typing import Dict, Any, Optional
from urllib.parse import urlencode
from src.broker.base import BaseBroker
from src.config.manager import ConfigManager

logger = logging.getLogger(__name__)

BASE_URL = 'https://api.mexc.com'

class MexcFuturesBroker(BaseBroker):
    """
    Broker implementation for MEXC Futures API V1.
    Supports leverage, long/short positions, and margin.
    """

    def __init__(self, api_key: str = None, api_secret: str = None):
        self.api_key = api_key or os.environ.get("MEXC_API_KEY")
        self.api_secret = api_secret or os.environ.get("MEXC_API_SECRET")

        if not self.api_key or not self.api_secret:
            raise ValueError("MEXC API credentials are required for Futures trading.")
        
        self.config_manager = ConfigManager()
        self.leverage = self.config_manager._get_config_value("leverage", 1)
        logger.info(f"MexcFuturesBroker initialized. Default Leverage: {self.leverage}x")

    def _sign(self, timestamp: str, param_string: str = "") -> str:
        """
        Signature logic for MEXC Futures V1:
        accessKey + timestamp + parameterString
        """
        target_string = self.api_key + timestamp + param_string
        return hmac.new(
            self.api_secret.encode('utf-8'),
            target_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

    def _request(self, method: str, uri: str, params: Dict = None) -> Dict:
        url = f"{BASE_URL}{uri}"
        timestamp = str(int(time.time() * 1000))
        
        param_string = ""
        if params:
            if method == 'GET' or method == 'DELETE':
                # Sort and encode for GET
                sorted_params = sorted(params.items())
                param_string = urlencode(sorted_params)
            else:
                # Use JSON string for POST
                param_string = json.dumps(params)

        signature = self._sign(timestamp, param_string)

        headers = {
            'ApiKey': self.api_key,
            'Request-Time': timestamp,
            'Signature': signature,
            'Content-Type': 'application/json'
        }

        try:
            if method == 'GET':
                response = requests.get(url, params=params, headers=headers, timeout=15)
            else:
                response = requests.post(url, data=param_string, headers=headers, timeout=15)
            
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"MEXC Futures API Error ({method} {uri}): {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Response: {e.response.text}")
            return {"error": str(e)}

    def get_usdt_balance(self) -> float:
        """Fetch Futures Account Balance."""
        uri = "/api/v1/private/account/assets"
        res = self._request('GET', uri)
        
        if "data" in res:
            for asset in res["data"]:
                if asset["currency"] == "USDT":
                    return float(asset["availableBalance"])
        return 0.0

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float, price: float = None) -> Dict:
        """
        Place a Futures Order.
        Side mapping for Futures:
        1: Open Long, 2: Close Short, 3: Open Short, 4: Close Long
        """
        uri = "/api/v1/private/order/create"
        
        # Simplified side mapping for TiburonBot integration
        # BUY usually means Open Long or Close Short.
        # SELL usually means Open Short or Close Long.
        # We'll need to refine this based on existing positions.
        
        # Default to Open Long / Open Short for now
        futures_side = 1 if side.upper() == 'BUY' else 3
        
        params = {
            "symbol": symbol,
            "side": futures_side,
            "type": 5 if order_type.upper() == 'MARKET' else 1, # 5 = Market, 1 = Limit
            "vol": quantity,
            "leverage": self.leverage,
            "openType": 1 # 1 = Isolated, 2 = Cross
        }
        
        if price and order_type.upper() == 'LIMIT':
            params["price"] = price

        return self._request('POST', uri, params)

    def close_position(self, symbol: str) -> Dict:
        """Closes any open position for the symbol."""
        # First, find open positions
        uri = "/api/v1/private/position/open_positions"
        res = self._request('GET', uri, {"symbol": symbol})
        
        if "data" in res and res["data"]:
            pos = res["data"][0]
            side = pos["side"] # 1 = Long, 2 = Short
            close_side = 4 if side == 1 else 2 # 4 = Close Long, 2 = Close Short
            
            close_uri = "/api/v1/private/order/create"
            params = {
                "symbol": symbol,
                "side": close_side,
                "type": 5, # Market
                "vol": pos["vol"],
                "leverage": pos["leverage"],
                "openType": pos["openType"]
            }
            return self._request('POST', close_uri, params)
        
        return {"error": "No open position found"}
