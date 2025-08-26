import os
import time
import hmac
import hashlib
import requests
import logging

logger = logging.getLogger(__name__)

# It's better for the main entrypoint to call load_dotenv()
# from dotenv import load_dotenv
# load_dotenv()

BASE_URL = 'https://api.mexc.com'

def get_account_info() -> dict:
    """
    Retrieves account information, including asset balances.
    :return: A dictionary containing the API response, specifically the 'balances'.
    """
    api_key = os.getenv('MEXC_API_KEY')
    api_secret = os.getenv('MEXC_API_SECRET')

    if not api_key or not api_secret:
        logger.error("MEXC API Key and/or Secret not configured.")
        return {"error": "API credentials not set."}

    endpoint = "/api/v3/account"
    url = BASE_URL + endpoint

    timestamp = int(time.time() * 1000)
    params = {'timestamp': timestamp}
    query_string = '&'.join([f"{key}={value}" for key, value in params.items()])

    signature = hmac.new(api_secret.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()
    params['signature'] = signature

    headers = {'X-MEXC-APIKEY': api_key}

    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching account info: {e}")
        return {"error": str(e)}

def get_usdt_balance() -> float:
    """
    Retrieves the free USDT balance from the account.
    :return: The available USDT balance as a float, or 0.0 if not found or on error.
    """
    account_info = get_account_info()
    if "error" in account_info or 'balances' not in account_info:
        logger.warning("Could not retrieve account info or balances to get USDT balance.")
        return 0.0

    for balance in account_info['balances']:
        if balance['asset'] == 'USDT':
            try:
                return float(balance['free'])
            except (ValueError, KeyError):
                logger.error("Error converting USDT balance to float.", exc_info=True)
                return 0.0

    logger.warning("USDT balance not found in account info.")
    return 0.0

def place_order(symbol: str, side: str, order_type: str, quantity: float) -> dict:
    """
    Places an order on the MEXC exchange.

    :param symbol: The trading symbol (e.g., 'BTCUSDT').
    :param side: 'BUY' or 'SELL'.
    :param order_type: 'MARKET' or 'LIMIT'.
    :param quantity: The quantity to trade.
    :return: A dictionary containing the API response.
    """
    # Read API keys from environment inside the function
    api_key = os.getenv('MEXC_API_KEY')
    api_secret = os.getenv('MEXC_API_SECRET')

    if not api_key or not api_secret:
        logger.error("MEXC API Key and/or Secret not configured.")
        return {"error": "API credentials not set."}

    endpoint = "/api/v3/order"
    url = BASE_URL + endpoint

    timestamp = int(time.time() * 1000)

    params = {
        'symbol': symbol,
        'side': side,
        'type': order_type,
        'quantity': quantity,
        'timestamp': timestamp
    }

    query_string = '&'.join([f"{key}={value}" for key, value in params.items()])

    signature = hmac.new(api_secret.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()
    params['signature'] = signature

    headers = {
        'X-MEXC-APIKEY': api_key,
        'Content-Type': 'application/json'
    }

    try:
        logger.info(f"Placing {side} {order_type} order for {quantity} {symbol}...")
        response = requests.post(url, headers=headers, params=params)
        response.raise_for_status()
        response_data = response.json()
        logger.info(f"Order placed successfully: {response_data}")
        return response_data
    except requests.exceptions.RequestException as e:
        logger.error(f"Error placing order for {symbol}: {e}")
        if e.response:
            logger.error(f"Error response from server: {e.response.json()}")
        return {"error": str(e)}

def place_sl_tp_order(symbol: str, side: str, quantity: float, stop_price: float, order_type: str) -> dict:
    """
    Places a Stop Loss or Take Profit order on the MEXC exchange.
    Note: This function is designed to be called after a main order has been placed.

    :param symbol: The trading symbol (e.g., 'BTCUSDT').
    :param side: 'BUY' or 'SELL'.
    :param quantity: The quantity to trade.
    :param stop_price: The price at which to trigger the order.
    :param order_type: 'STOP_LOSS_MARKET' or 'TAKE_PROFIT_MARKET'.
    :return: A dictionary containing the API response.
    """
    api_key = os.getenv('MEXC_API_KEY')
    api_secret = os.getenv('MEXC_API_SECRET')

    if not api_key or not api_secret:
        logger.error("MEXC API Key and/or Secret not configured.")
        return {"error": "API credentials not set."}

    endpoint = "/api/v3/order"
    url = BASE_URL + endpoint

    timestamp = int(time.time() * 1000)

    params = {
        'symbol': symbol,
        'side': side,
        'type': order_type,
        'quantity': quantity,
        'stopPrice': stop_price,
        'timestamp': timestamp
    }

    query_string = '&'.join([f"{key}={value}" for key, value in params.items()])

    signature = hmac.new(api_secret.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()
    params['signature'] = signature

    headers = {
        'X-MEXC-APIKEY': api_key,
        'Content-Type': 'application/json'
    }

    try:
        logger.info(f"Placing {order_type} order for {quantity} {symbol} at {stop_price}...")
        response = requests.post(url, headers=headers, params=params)
        response.raise_for_status()
        response_data = response.json()
        logger.info(f"Order placed successfully: {response_data}")
        return response_data
    except requests.exceptions.RequestException as e:
        logger.error(f"Error placing {order_type} order for {symbol}: {e}")
        if e.response:
            logger.error(f"Error response from server: {e.response.json()}")
        return {"error": str(e)}
