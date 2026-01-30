import logging
import pandas as pd
from src.data.mexc_fetcher import get_mexc_candles, get_ticker_price

logger = logging.getLogger(__name__)

def get_live_price(symbol: str) -> float:
    """
    Fetches the latest price for a given symbol.
    Now delegates to MEXC fetcher (was Binance).

    Args:
        symbol (str): The trading symbol (e.g., 'BTCUSDT').

    Returns:
        float: The latest price, or 0.0 if an error occurs.
    """
    logger.debug(f"Executing {__name__}.get_live_price for symbol: {symbol}...")
    return get_ticker_price(symbol)

def get_price_history(symbol: str, interval: str = '1h', limit: int = 100) -> pd.Series:
    """
    Fetches historical klines for a given symbol.
    Now delegates to MEXC fetcher (was Binance).

    Args:
        symbol (str): The trading symbol (e.g., 'BTCUSDT').
        interval (str): The kline interval (e.g., '1h', '4h', '1d').
        limit (int): The number of klines to fetch.

    Returns:
        pd.Series: A pandas Series of close prices, or an empty Series if an error occurs.
    """
    logger.debug(f"Fetching historical prices for {symbol} via MEXC...")
    try:
        df = get_mexc_candles(symbol, interval=interval, limit=limit)
        if df.empty:
            return pd.Series(dtype=float)

        # Return close price as Series
        return df['close']
    except Exception as e:
        logger.error(f"Failed to fetch price history for {symbol}: {e}")
        return pd.Series(dtype=float)
