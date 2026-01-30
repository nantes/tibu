import logging
import requests
import pandas as pd
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

BASE_URL = 'https://api.mexc.com'

@retry_with_backoff(retries=3, backoff_in_seconds=5)
def get_mexc_candles(symbol: str, interval: str = '60m', limit: int = 100) -> pd.DataFrame:
    """
    Fetches historical klines for a given symbol from MEXC public API.

    Args:
        symbol (str): The trading symbol (e.g., 'BTCUSDT').
        interval (str): The kline interval (e.g., '60m').
                        MEXC usually uses '60m' for 1 hour.
        limit (int): The number of klines to fetch.

    Returns:
        pd.DataFrame: DataFrame with columns ['open', 'high', 'low', 'close', 'volume'],
                      indexed by UTC timestamp.
    """
    logger.debug(f"Fetching MEXC candles for {symbol} (interval={interval}, limit={limit})...")

    # Simple mapping for common intervals if needed
    interval_map = {
        '1h': '60m',
        '4h': '4h',
        '1d': '1d'
    }
    # Use mapped interval if available, else original
    api_interval = interval_map.get(interval, interval)

    uri = "/api/v3/klines"
    url = f"{BASE_URL}{uri}"

    params = {
        'symbol': symbol,
        'interval': api_interval,
        'limit': limit
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()

        data = response.json()

        # MEXC kline format (similar to Binance):
        # [
        #   1633423200000,      // Open time
        #   "49234.1",          // Open
        #   "49588.6",          // High
        #   "49120.3",          // Low
        #   "49432.5",          // Close
        #   "1234.56",          // Volume
        #   1633426799999,      // Close time
        #   "60000000.12"       // Quote asset volume
        # ]

        if not data:
            logger.warning(f"No candle data returned for {symbol}.")
            return pd.DataFrame()

        df = pd.DataFrame(data)

        # Ensure we have enough columns
        if df.shape[1] < 6:
             logger.error(f"Unexpected data format from MEXC: {df.head()}")
             return pd.DataFrame()

        # Select relevant columns by index (first 6)
        df = df.iloc[:, [0, 1, 2, 3, 4, 5]]
        df.columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']

        # Convert types
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
        numeric_cols = ['open', 'high', 'low', 'close', 'volume']
        df[numeric_cols] = df[numeric_cols].astype(float)

        # Set index
        df.set_index('timestamp', inplace=True)

        logger.debug(f"Successfully fetched {len(df)} candles for {symbol}.")
        return df

    except Exception as e:
        logger.error(f"Error fetching MEXC candles for {symbol}: {e}")
        return pd.DataFrame()

@retry_with_backoff(retries=3, backoff_in_seconds=2)
def get_ticker_price(symbol: str) -> float:
    """
    Fetches the latest price for a given symbol from MEXC public API.

    Args:
        symbol (str): The trading symbol (e.g., 'BTCUSDT').

    Returns:
        float: The latest price, or 0.0 if an error occurs.
    """
    logger.debug(f"Fetching MEXC ticker price for {symbol}...")
    uri = "/api/v3/ticker/price"
    url = f"{BASE_URL}{uri}"
    params = {'symbol': symbol}

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        # MEXC /api/v3/ticker/price with symbol param returns:
        # { "symbol": "BTCUSDT", "price": "60000.00" }

        if isinstance(data, dict) and 'price' in data:
            price = float(data['price'])
            logger.debug(f"MEXC price for {symbol}: {price}")
            return price
        else:
             logger.error(f"Unexpected price format from MEXC for {symbol}: {data}")
             return 0.0

    except Exception as e:
        logger.error(f"Error fetching MEXC price for {symbol}: {e}")
        return 0.0
