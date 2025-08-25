print("--- Loading analysis module ---")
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
        assert all(not isinstance(v, dict) for v in weights.values()), \
            "FATAL: AnalysisEngine received a nested dictionary of weights instead of a specific regime's weights."
        self.weights = weights
        self.confluence_threshold = confluence_threshold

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

    def get_technical_signal(self, context, params: dict) -> int:
        """
        Wrapper to call the technical signal generation function, passing dynamic parameters.
        """
        return get_technical_signal(context, params)
