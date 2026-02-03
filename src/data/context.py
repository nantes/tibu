import pandas as pd
import pandas_ta as ta
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class MarketDataContext:
    """
    A centralized context for market data and pre-computed technical indicators.
    Now supports Multi-Timeframe analysis (Primary, Secondary, Tertiary).
    """
    def __init__(self,
                 price_df: pd.DataFrame,
                 pair_symbol: str,
                 precompute: bool = True,
                 atr_length: int = 14,
                 secondary_df: Optional[pd.DataFrame] = None,
                 tertiary_df: Optional[pd.DataFrame] = None):
        """
        Initializes the MarketDataContext.

        Args:
            price_df (pd.DataFrame): The PRIMARY OHLCV price data.
            pair_symbol (str): The trading pair symbol (e.g., 'BTC/USD').
            precompute (bool): Whether to calculate indicators immediately.
            atr_length (int): The period for the ATR calculation.
            secondary_df (pd.DataFrame, optional): Secondary timeframe data (e.g., 1h).
            tertiary_df (pd.DataFrame, optional): Tertiary timeframe data (e.g., 15m).
        """
        logger.debug(f"Executing {__name__}.MarketDataContext.__init__...")
        if price_df is None or price_df.empty:
            raise ValueError("Price DataFrame cannot be None or empty.")
        if not pair_symbol:
            raise ValueError("Pair symbol cannot be None or empty.")

        self.price_df = price_df.copy()
        self.secondary_df = secondary_df.copy() if secondary_df is not None and not secondary_df.empty else None
        self.tertiary_df = tertiary_df.copy() if tertiary_df is not None and not tertiary_df.empty else None

        self.pair_symbol = pair_symbol
        self.atr_length = atr_length

        if precompute:
            self.precompute_indicators()
        else:
            logger.info(f"⚡ Bolt: Skipping indicator precomputation for {pair_symbol} (Light Cycle Optimization)")

        logger.debug(f"{__name__}.MarketDataContext.__init__ completed.")

    def precompute_indicators(self):
        """
        Calculates and attaches all necessary technical indicators to all DataFrames.
        """
        logger.debug(f"Executing {__name__}.precompute_indicators...")

        # --- PRIMARY TIMEFRAME ---
        self._calculate_ta(self.price_df)

        # --- SECONDARY TIMEFRAME ---
        if self.secondary_df is not None:
            self._calculate_ta(self.secondary_df)

        # --- TERTIARY TIMEFRAME ---
        if self.tertiary_df is not None:
            self._calculate_ta(self.tertiary_df)

        logger.debug(f"{__name__}.precompute_indicators completed.")

    def _calculate_ta(self, df: pd.DataFrame):
        """Helper to calculate standard TA on a dataframe."""
        if df is None or df.empty:
            return

        # Standardize column names to lowercase for pandas-ta
        df.columns = [c.lower() for c in df.columns]
        close_col = 'close'

        # SMA
        df.ta.sma(close=close_col, length=50, append=True)
        # SMA 200 for regime/trend - Dynamic fallback
        sma200_len = 200 if len(df) >= 200 else len(df)
        if sma200_len > 1:
            df.ta.sma(close=close_col, length=sma200_len, append=True)
            # Rename the column to SMA_200 for consistency if it used a shorter length
            if sma200_len != 200:
                df.rename(columns={f'SMA_{sma200_len}': 'SMA_200'}, inplace=True)

        # RSI
        df.ta.rsi(close=close_col, length=14, append=True)

        # BBands
        df.ta.bbands(close=close_col, length=20, append=True)

        # ATR
        df.ta.atr(length=self.atr_length, append=True)

    def get_current_price(self) -> float:
        """Returns the most recent closing price from the PRIMARY timeframe."""
        if self.price_df.empty:
            logger.warning("Price data is empty, cannot get current price.")
            return None
        return self.price_df['close'].iloc[-1]

    def get_secondary_price(self) -> Optional[float]:
        """Returns the most recent closing price from the SECONDARY timeframe."""
        if self.secondary_df is None or self.secondary_df.empty:
            return None
        return self.secondary_df['close'].iloc[-1]

    def get_pair_symbol(self) -> str:
        """Returns the trading pair symbol for this context."""
        return self.pair_symbol
