import pandas as pd
import pandas_ta as ta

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
        if price_df is None or price_df.empty:
            raise ValueError("Price DataFrame cannot be None or empty.")

        self.price_df = price_df.copy()
        self.precompute_indicators()

    def precompute_indicators(self):
        """
        Calculates and attaches all necessary technical indicators to the internal DataFrame.
        """
        # Simple Moving Averages
        self.price_df.ta.sma(length=50, append=True)
        self.price_df.ta.sma(length=200, append=True)

        # Relative Strength Index
        self.price_df.ta.rsi(length=14, append=True)

        # Bollinger Bands
        self.price_df.ta.bbands(length=20, append=True)

        # Average True Range (for volatility)
        self.price_df.ta.atr(length=14, append=True)
