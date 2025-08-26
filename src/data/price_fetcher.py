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
    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
    try:
        response = requests.get(url)
        response.raise_for_status()  # Raise an exception for bad status codes
        data = response.json()
        return float(data['price'])
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching price from Binance for {symbol}: {e}", exc_info=True)
        return 0.0
    except (KeyError, ValueError) as e:
        logger.error(f"Error parsing price from Binance response for {symbol}: {e}", exc_info=True)
        return 0.0
