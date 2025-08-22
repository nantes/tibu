import pandas as pd
import pandas_ta as ta
import numpy as np

class AnalysisEngine:
    """
    The analytical brain of the TIBURON-01 system.
    It synthesizes signals from all layers into a final trading decision.
    """
    def __init__(self, weights: dict, confluence_threshold: float = 0.7):
        """
        Initializes the AnalysisEngine with specific weights and a threshold.

        :param weights: A dictionary of weights for each analysis layer.
        :param confluence_threshold: The score threshold to trigger a LONG/SHORT signal.
        """
        self.weights = weights
        self.confluence_threshold = confluence_threshold

    def get_technical_signal(self, price_df: pd.DataFrame) -> int:
        """
        Generates a trading signal based on a confluence of technical indicators.
        A signal is generated if at least 2 of 3 indicators agree.
        - Trend: Price vs. SMA(50)
        - Momentum: RSI(14)
        - Volatility: Bollinger Bands(20)
        """
        if price_df.empty or len(price_df) < 50:  # Need at least 50 periods for SMA(50)
            return 0

        # Create a copy to avoid modifying the original DataFrame
        df = price_df.copy()

        # Santiment data uses lowercase 'close'. Ensure our DataFrame does too.
        if 'Close' in df.columns and 'close' not in df.columns:
            df.rename(columns={'Close': 'close'}, inplace=True)

        # Calculate indicators using pandas_ta on the 'close' column
        df.ta.sma(close=df['close'], length=50, append=True)
        df.ta.rsi(close=df['close'], length=14, append=True)
        df.ta.bbands(close=df['close'], length=20, append=True)

        # Get the latest values
        latest = df.iloc[-1]
        latest_close = latest['close']

        # Check for NaN values in the latest row for calculated indicators
        if pd.isna(latest['SMA_50']) or pd.isna(latest['RSI_14']) or pd.isna(latest['BBL_20_2.0']):
            return 0

        # --- Define Buy/Sell conditions for each indicator ---
        buy_signals = 0
        sell_signals = 0

        # 1. Trend Signal (SMA)
        if latest_close > latest['SMA_50']:
            buy_signals += 1
        elif latest_close < latest['SMA_50']:
            sell_signals += 1

        # 2. Momentum Signal (RSI)
        if latest['RSI_14'] < 30: # Oversold
            buy_signals += 1
        elif latest['RSI_14'] > 70: # Overbought
            sell_signals += 1

        # 3. Volatility Signal (Bollinger Bands)
        if latest_close <= latest['BBL_20_2.0']: # Touches or breaks below lower band
            buy_signals += 1
        elif latest_close >= latest['BBU_20_2.0']: # Touches or breaks above upper band
            sell_signals += 1

        # --- Final Confluence Check ---
        if buy_signals >= 2:
            return 1  # BUY
        elif sell_signals >= 2:
            return -1 # SELL
        else:
            return 0  # NEUTRAL

    def analyze(self, market_data: dict) -> str:
        """
        Calculates a final confluence score from all layer signals and
        returns a final trading signal ('LONG', 'SHORT', 'NEUTRAL').
        """
        # --- Volatility Filter ---
        # If volatility is unfavorable, immediately return NEUTRAL.
        if market_data.get('volatility', 1) == 0:
            print("Volatility filter activated. Market conditions unfavorable. Decision: NEUTRAL.")
            return 'NEUTRAL'

        score = 0.0
        # Exclude 'volatility' from score calculation; it's a filter, not a directional signal.
        directional_layers = [k for k in self.weights.keys() if k != 'volatility']

        for layer in directional_layers:
            signal = market_data.get(layer, 0)
            weight = self.weights.get(layer, 1.0)
            score += signal * weight

        # Adjust total_weight to only include directional layers
        total_weight = sum(self.weights.get(layer, 1.0) for layer in directional_layers)
        if total_weight == 0: return 'NEUTRAL'

        normalized_score = score / total_weight

        if normalized_score >= self.confluence_threshold:
            return 'LONG'
        elif normalized_score <= -self.confluence_threshold:
            return 'SHORT'
        else:
            return 'NEUTRAL'
