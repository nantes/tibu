import pandas as pd
import pandas_ta as ta

from src.signals.technical import get_technical_signal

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

    def analyze(self, market_data: dict) -> str:
        """
        Calculates a final confluence score from all layer signals and
        returns a final trading signal ('LONG', 'SHORT', 'NEUTRAL').
        """
        score = 0.0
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

    def get_technical_signal(self, price_df: pd.DataFrame) -> int:
        return get_technical_signal(price_df)
