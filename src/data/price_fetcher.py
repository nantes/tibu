import requests
import logging
import pandas as pd

logger = logging.getLogger(__name__)
BINANCE_API_URL = "https://api.binance.com/api/v3"

def get_live_price(symbol: str) -> float:
    """
    Fetches the latest price for a given symbol from the Binance public API.

    Args:
        symbol (str): The trading symbol (e.g., 'BTCUSDT').

    Returns:
        float: The latest price, or 0.0 if an error occurs.
    """
    logger.debug(f"Executing {__name__}.get_live_price for symbol: {symbol}...")
    url = f"{BINANCE_API_URL}/ticker/price?symbol={symbol}"
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()
        price = float(data['price'])
        logger.debug(f"{__name__}.get_live_price completed successfully. Price: {price}")
        return price
    except Exception as e:
        logger.error(f"Fallo en {__name__} al obtener precio para {symbol}: {e}")
        return 0.0

def get_price_history(symbol: str, interval: str = '1h', limit: int = 100) -> pd.Series:
    """
    Fetches historical klines for a given symbol from Binance.

    Args:
        symbol (str): The trading symbol (e.g., 'BTCUSDT').
        interval (str): The kline interval (e.g., '1h', '4h', '1d').
        limit (int): The number of klines to fetch.

    Returns:
        pd.Series: A pandas Series of close prices with a UTC DatetimeIndex,
                   or an empty Series if an error occurs.
    """
    logger.debug(f"Fetching historical prices for {symbol}...")
    url = f"{BINANCE_API_URL}/klines"
    params = {
        'symbol': symbol,
        'interval': interval,
        'limit': limit
    }
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        klines = response.json()

        if not klines:
            return pd.Series(dtype=float)

        # Binance klines format: [timestamp, open, high, low, close, volume, ...]
        # k[0] is Open Time, k[4] is Close Price

        df = pd.DataFrame(klines, columns=[
            'open_time', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'qav', 'num_trades', 'taker_buy_base', 'taker_buy_quote', 'ignore'
        ])

        # Convert close price to float
        df['close'] = df['close'].astype(float)

        # Convert open_time to datetime and set as index (UTC)
        df['open_time'] = pd.to_datetime(df['open_time'], unit='ms')
        df.set_index('open_time', inplace=True)

        # Localize to UTC if not already (pd.to_datetime with unit='ms' is naive usually)
        if df.index.tz is None:
            df.index = df.index.tz_localize('UTC')
        else:
            df.index = df.index.tz_convert('UTC')

        return df['close']

    except Exception as e:
        logger.error(f"Failed to fetch price history for {symbol}: {e}")
        return pd.Series(dtype=float)
