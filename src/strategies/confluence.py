import logging
from src.strategies.base import BaseStrategy
from src.config.manager import ConfigManager

logger = logging.getLogger(__name__)

class ConfluenceStrategy(BaseStrategy):
    """
    A strategy that combines multiple signals (confluence) to make a decision.
    This was the original logic of the AnalysisEngine.
    """
    def __init__(self, weights: dict, echo_analyzer, ecosystem_analyzer, confluence_threshold: float = 0.7, fng_aggression_factor: float = 0.1):
        """
        Initializes the ConfluenceStrategy.

        :param weights: A dictionary of weights for each analysis layer.
        :param echo_analyzer: An instance of the EchoAnalyzer.
        :param ecosystem_analyzer: An instance of the EcosystemAnalyzer.
        :param confluence_threshold: The base score threshold to trigger a trade.
        :param fng_aggression_factor: The factor by which to adjust the threshold based on F&G signal.
        """
        logger.debug(f"Executing {__name__}.ConfluenceStrategy.__init__...")
        self.weights = weights
        self.echo_analyzer = echo_analyzer
        self.ecosystem_analyzer = ecosystem_analyzer
        self.base_confluence_threshold = confluence_threshold
        self.fng_aggression_factor = fng_aggression_factor
        logger.debug(f"{__name__}.ConfluenceStrategy.__init__ completed.")


    def analyze(self, market_data: dict) -> str:
        """
        Calculates a final confluence score from all layer signals and
        returns a final trading signal ('LONG', 'SHORT', 'NEUTRAL').
        This logic was moved from the original AnalysisEngine.
        """
        logger.debug(f"Executing {__name__}.analyze...")
        # --- Volatility Filter ---
        if market_data.get('volatility', 1) == 0:
            logger.info("Volatility filter activated. Market conditions unfavorable. Decision: NEUTRAL.")
            logger.debug(f"{__name__}.analyze completed. Result: NEUTRAL")
            return 'NEUTRAL'

        # --- Abyssal Vision Override ---
        # If the microstructure sense detects a clear, actionable wall, it has absolute authority.
        microstructure_signal = market_data.get('microstructure', 0)
        if microstructure_signal == 1:
            logger.info("ABYSSAL VISION OVERRIDE: Strong support wall detected. Forcing LONG decision.")
            return 'LONG'
        if microstructure_signal == -1:
            logger.info("ABYSSAL VISION OVERRIDE: Strong resistance wall detected. Forcing SHORT decision.")
            return 'SHORT'

        # --- Generate Echo Signal ---
        # The echo sense is purely internal, using the database of past trades.
        # It must be called before the main score calculation.
        logger.debug("Generating echo signal...")
        market_data['echo'] = self.echo_analyzer.generate_signal(market_data)
        logger.info(f"Echo signal generated: {market_data['echo']}")

        # --- Generate Ecosystem Signal ---
        if 'ecosystem' not in market_data:
            logger.debug("Generating ecosystem signal via Analyzer...")
            if self.ecosystem_analyzer:
                market_data['ecosystem'] = self.ecosystem_analyzer.generate_signal()
            else:
                market_data['ecosystem'] = 0
        logger.info(f"Ecosystem signal: {market_data['ecosystem']}")

        # --- Dynamic Weight Adjustment for Sentiment Frenzy ---
        local_weights = self.weights.copy() # Work with a copy to avoid side effects
        sentiment_data = market_data.get('sentiment', {'frenzy_mode_active': False})

        if sentiment_data.get('frenzy_mode_active', False):
            config = ConfigManager()
            frenzy_multiplier = config.get_sentiment_frenzy_multiplier()
            original_weight = local_weights.get('sentiment', 0)
            amplified_weight = original_weight * frenzy_multiplier
            local_weights['sentiment'] = amplified_weight
            logger.info(f"SENTIMENT FRENZY DETECTED! Amplifying sentiment weight from {original_weight} to {amplified_weight}")

        # --- Score Calculation ---
        logger.debug("Calculating final score...")
        score = 0.0
        # The 'echo' signal is now part of the directional layers
        directional_layers = [k for k in local_weights.keys() if k != 'volatility']

        for layer in directional_layers:
            # The sentiment signal is nested in a dict
            if layer == 'sentiment':
                signal = sentiment_data.get('signal', 0)
            else:
                signal = market_data.get(layer, 0)

            # Ensure signal is a number, default to 0 if missing
            signal = signal if isinstance(signal, (int, float)) else 0

            weight = local_weights.get(layer, 1.0)
            score += signal * weight
            logger.debug(f"Layer '{layer}': signal={signal}, weight={weight}, cumulative_score={score}")

        # Adjust total_weight to only include directional layers
        total_weight = sum(local_weights.get(layer, 1.0) for layer in directional_layers)
        if total_weight == 0:
            logger.warning("Total weight for directional layers is zero. Returning NEUTRAL.")
            logger.debug(f"{__name__}.analyze completed. Result: NEUTRAL")
            return 'NEUTRAL'

        # --- Ecosystem Veto ---
        # If the ecosystem signal is divergent (-1), penalize the score severely.
        # This acts as a veto on low-conviction trades.
        if market_data.get('ecosystem') == -1:
            penalty = total_weight # A strong penalty
            score -= penalty
            logger.info(f"ECOSYSTEM VETO: Divergence detected. Penalizing score by {penalty}. New score: {score}")

        normalized_score = score / total_weight
        logger.info(f"Final score: {score}, Total weight: {total_weight}, Normalized score: {normalized_score:.4f}")

        # --- Fear & Greed Threshold Adjustment ---
        fear_greed_signal = market_data.get('fear_greed', 0)
        adjusted_threshold = self.base_confluence_threshold
        if fear_greed_signal == 1: # Fear -> More Aggressive
            adjusted_threshold = self.base_confluence_threshold * (1 - self.fng_aggression_factor)
            logger.info(f"F&G MODULATOR: Extreme Fear detected. Threshold relaxed to {adjusted_threshold:.4f}")
        elif fear_greed_signal == -1: # Greed -> More Cautious
            adjusted_threshold = self.base_confluence_threshold * (1 + self.fng_aggression_factor)
            logger.info(f"F&G MODULATOR: Extreme Greed detected. Threshold tightened to {adjusted_threshold:.4f}")

        if normalized_score >= adjusted_threshold:
            logger.info(f"Normalized score {normalized_score:.4f} >= adjusted threshold {adjusted_threshold:.4f}. Signal: LONG")
            result = 'LONG'
        elif normalized_score <= -adjusted_threshold:
            logger.info(f"Normalized score {normalized_score:.4f} <= adjusted threshold {-adjusted_threshold:.4f}. Signal: SHORT")
            result = 'SHORT'
        else:
            logger.info(f"Normalized score {normalized_score:.4f} is within adjusted thresholds. Signal: NEUTRAL")
            result = 'NEUTRAL'

        logger.debug(f"{__name__}.analyze completed. Result: {result}")
        return result
