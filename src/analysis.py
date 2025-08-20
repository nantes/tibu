import pandas as pd
import numpy as np
from .config.manager import load_weights

class AnalysisEngine:
    """
    The analytical brain of the TIBURON-01 system.
    It synthesizes signals from all layers into a final trading decision.
    """
    def __init__(self):
        config = load_weights()
        self.weights = config.get('weights', {})
        self.confluence_threshold = config.get('confluence_threshold', 0.7)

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
        # market_data is expected to be a dict like:
        # {'narrative': 1, 'technical': -1, 'sentiment': 1, ...}

        score = 0.0
        for layer, signal in market_data.items():
            weight = self.weights.get(layer, 1.0)
            score += signal * weight

        # Normalize the score based on the sum of all possible weights
        total_weight = sum(self.weights.values())
        if total_weight == 0: return 'NEUTRAL'

        normalized_score = score / total_weight

        if normalized_score >= self.confluence_threshold:
            return 'LONG'
        elif normalized_score <= -self.confluence_threshold:
            return 'SHORT'
        else:
            return 'NEUTRAL'
