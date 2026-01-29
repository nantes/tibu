import pandas as pd
import pandas_ta as ta
import logging

logger = logging.getLogger(__name__)

class MarketDataContext:
    """
    A centralized context for market data and pre-computed technical indicators.
    """
    def __init__(self, price_df: pd.DataFrame, pair_symbol: str, precompute: bool = True, atr_length: int = 14):
        """
        Initializes the MarketDataContext.

        Args:
            price_df (pd.DataFrame): The OHLCV price data.
            pair_symbol (str): The trading pair symbol (e.g., 'BTC/USD').
            precompute (bool): Whether to calculate indicators immediately.
            atr_length (int): The period for the ATR calculation.
        """
        logger.debug(f"Executing {__name__}.MarketDataContext.__init__...")
        if price_df is None or price_df.empty:
            raise ValueError("Price DataFrame cannot be None or empty.")
        if not pair_symbol:
            raise ValueError("Pair symbol cannot be None or empty.")

        self.price_df = price_df.copy()
        self.pair_symbol = pair_symbol
        self.atr_length = atr_length

        if precompute:
            self.precompute_indicators()
        else:
            logger.info(f"⚡ Bolt: Skipping indicator precomputation for {pair_symbol} (Light Cycle Optimization)")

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
        self.price_df.ta.atr(length=self.atr_length, append=True)
        logger.debug(f"{__name__}.precompute_indicators completed.")

    def get_current_price(self) -> float:
        """Returns the most recent closing price."""
        if self.price_df.empty:
            logger.warning("Price data is empty, cannot get current price.")
            return None
        return self.price_df['close'].iloc[-1]

    def get_pair_symbol(self) -> str:
        """Returns the trading pair symbol for this context."""
        return self.pair_symbol
