print("--- Loading analysis module ---")
import pandas as pd
import pandas_ta as ta

from src.config.manager import ConfigManager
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
        if market_data.get('volatility', 1) == 0:
            print("Volatility filter activated. Market conditions unfavorable. Decision: NEUTRAL.")
            return 'NEUTRAL'

        # --- Dynamic Weight Adjustment for Sentiment Frenzy ---
        local_weights = self.weights.copy() # Work with a copy to avoid side effects
        sentiment_data = market_data.get('sentiment', {'frenzy_mode_active': False})

        if sentiment_data.get('frenzy_mode_active', False):
            config = ConfigManager()
            frenzy_multiplier = config.get_sentiment_frenzy_multiplier()
            original_weight = local_weights.get('sentiment', 0)
            amplified_weight = original_weight * frenzy_multiplier
            local_weights['sentiment'] = amplified_weight
            print(f"SENTIMENT FRENZY DETECTED! Amplifying sentiment weight from {original_weight} to {amplified_weight}")

        # --- Score Calculation ---
        score = 0.0
        directional_layers = [k for k in local_weights.keys() if k != 'volatility']

        for layer in directional_layers:
            # The sentiment signal is now nested in a dict
            if layer == 'sentiment':
                signal = sentiment_data.get('signal', 0)
            else:
                signal = market_data.get(layer, 0)

            weight = local_weights.get(layer, 1.0)
            score += signal * weight

        # Adjust total_weight to only include directional layers
        total_weight = sum(local_weights.get(layer, 1.0) for layer in directional_layers)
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
