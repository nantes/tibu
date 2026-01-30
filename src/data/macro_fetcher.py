import logging
import yfinance as yf
import pandas as pd
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

@retry_with_backoff(retries=3, backoff_in_seconds=5)
def get_macro_history(symbol: str, period: str = '1mo', interval: str = '1h') -> pd.Series:
    """
    Fetches historical macro data (e.g., S&P 500, DXY) using yfinance.

    Args:
        symbol (str): Ticker symbol (e.g., '^GSPC', 'DX-Y.NYB').
        period (str): Data period to download (default: '1mo').
        interval (str): Data interval (default: '1h').

    Returns:
        pd.Series: Close prices indexed by UTC DatetimeIndex.
    """
    logger.debug(f"Fetching macro history for {symbol} (period={period}, interval={interval})...")

    try:
        ticker = yf.Ticker(symbol)
        history = ticker.history(period=period, interval=interval)

        if history.empty:
            logger.warning(f"No macro data found for {symbol}.")
            return pd.Series(dtype=float)

        # Ensure index is datetime and localized to UTC
        if not isinstance(history.index, pd.DatetimeIndex):
             history.index = pd.to_datetime(history.index)

        if history.index.tz is None:
            history.index = history.index.tz_localize('UTC')
        else:
            history.index = history.index.tz_convert('UTC')

        logger.debug(f"Successfully fetched {len(history)} data points for {symbol}.")
        return history['Close']

    except Exception as e:
        logger.error(f"Error fetching macro history for {symbol}: {e}")
        return pd.Series(dtype=float)
