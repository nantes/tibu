import pandas as pd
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

    def _calculate_sma(self, df: pd.DataFrame, window: int = 20) -> pd.DataFrame:
        """Calculates the Simple Moving Average."""
        df[f'SMA_{window}'] = df['Close'].rolling(window=window).mean()
        return df

    def get_technical_signal(self, price_df: pd.DataFrame) -> int:
        """Generates a trading signal based on the price vs. SMA."""
        if price_df.empty or len(price_df) < 20: return 0

        df_with_sma = self._calculate_sma(price_df.copy())
        latest_close = df_with_sma['Close'].iloc[-1]
        latest_sma = df_with_sma['SMA_20'].iloc[-1]

        if np.isnan(latest_close) or np.isnan(latest_sma): return 0
        if latest_close > latest_sma: return 1
        elif latest_close < latest_sma: return -1
        return 0

    def analyze(self, market_data: dict) -> str:
        """
        Calculates a final confluence score from all layer signals and
        returns a final trading signal ('LONG', 'SHORT', 'NEUTRAL').
        """
        score = 0.0
        # Ensure all possible layers are considered, defaulting to 0 if signal is missing
        all_layers = self.weights.keys()
        for layer in all_layers:
            signal = market_data.get(layer, 0)
            weight = self.weights.get(layer, 1.0)
            score += signal * weight

        total_weight = sum(self.weights.values())
        if total_weight == 0: return 'NEUTRAL'

        normalized_score = score / total_weight

        if normalized_score >= self.confluence_threshold:
            return 'LONG'
        elif normalized_score <= -self.confluence_threshold:
            return 'SHORT'
        else:
            return 'NEUTRAL'
