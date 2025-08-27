import requests
import logging

logger = logging.getLogger(__name__)

def get_live_price(symbol: str) -> float:
    """
    Fetches the latest price for a given symbol from the Binance public API.

    Args:
        symbol (str): The trading symbol (e.g., 'BTCUSDT').

    Returns:
        float: The latest price, or 0.0 if an error occurs.
    """
    logger.debug(f"Executing {__name__}.get_live_price for symbol: {symbol}...")
    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()  # Raise an exception for bad status codes
        data = response.json()
        price = float(data['price'])
        logger.debug(f"{__name__}.get_live_price completed successfully. Price: {price}")
        return price
    except Exception as e:
        logger.error(f"Fallo en {__name__} al obtener precio para {symbol}: {e}")
        return 0.0
