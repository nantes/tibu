import pandas as pd
import pandas_ta as ta
import logging

logger = logging.getLogger(__name__)

class MarketDataContext:
    """
    A centralized context for market data and pre-computed technical indicators.
    """
    def __init__(self, price_df: pd.DataFrame):
        """
        Initializes the MarketDataContext.

        Args:
            price_df (pd.DataFrame): The OHLCV price data.
        """
        logger.debug(f"Executing {__name__}.MarketDataContext.__init__...")
        if price_df is None or price_df.empty:
            raise ValueError("Price DataFrame cannot be None or empty.")

        self.price_df = price_df.copy()
        self.precompute_indicators()
        logger.debug(f"{__name__}.MarketDataContext.__init__ completed.")

    def precompute_indicators(self):
        """
        Calculates and attaches all necessary technical indicators to the internal DataFrame.
        """
        logger.debug(f"Executing {__name__}.precompute_indicators...")
        # Simple Moving Averages
        self.price_df.ta.sma(length=50, append=True)
        # La directiva especifica un método de cálculo explícito para el SMA_200.
        # Se maneja la diferencia de mayúsculas/minúsculas en la columna 'close'.
        close_col = 'close' if 'close' in self.price_df.columns else 'Close'
        if close_col in self.price_df.columns:
            self.price_df['SMA_200'] = ta.sma(self.price_df[close_col], length=200)

        # Relative Strength Index
        self.price_df.ta.rsi(length=14, append=True)

        # Bollinger Bands
        self.price_df.ta.bbands(length=20, append=True)

        # Average True Range (for volatility)
        self.price_df.ta.atr(length=14, append=True)
        logger.debug(f"{__name__}.precompute_indicators completed.")
