import logging
from src.strategies.base import BaseStrategy
from src.config.manager import ConfigManager
from src.data.context import MarketDataContext
import pandas_ta as ta

logger = logging.getLogger(__name__)

class ConfluenceStrategy(BaseStrategy):
    """
    A strategy that combines multiple signals (confluence) to make a decision.
    Now supports Multi-Timeframe Alignment Checks.
    """
    def __init__(self, weights: dict, echo_analyzer, ecosystem_analyzer, confluence_threshold: float = 0.7, fng_aggression_factor: float = 0.1, secondary_rsi_overbought: int = 70, secondary_rsi_oversold: int = 30, **kwargs):
        """
        Initializes the ConfluenceStrategy.

        :param weights: A dictionary of weights for each analysis layer.
        :param echo_analyzer: An instance of the EchoAnalyzer.
        :param ecosystem_analyzer: An instance of the EcosystemAnalyzer.
        :param confluence_threshold: The base score threshold to trigger a trade.
        :param fng_aggression_factor: The factor by which to adjust the threshold based on F&G signal.
        :param secondary_rsi_overbought: RSI threshold for secondary timeframe overbought check (default 70).
        :param secondary_rsi_oversold: RSI threshold for secondary timeframe oversold check (default 30).
        :param kwargs: Additional parameters (logic switches):
            - use_volatility_filter (0/1)
            - use_abyssal_override (0/1)
            - use_echo_signal (0/1)
            - use_sentiment_frenzy (0/1)
            - use_ecosystem_veto (0/1)
            - use_timeframe_alignment (0/1)
        """
        logger.debug(f"Executing {__name__}.ConfluenceStrategy.__init__...")
        self.weights = weights
        self.echo_analyzer = echo_analyzer
        self.ecosystem_analyzer = ecosystem_analyzer
        self.base_confluence_threshold = confluence_threshold
        self.fng_aggression_factor = fng_aggression_factor
        self.secondary_rsi_overbought = secondary_rsi_overbought
        self.secondary_rsi_oversold = secondary_rsi_oversold
        self.params = kwargs

        # --- Adaptive Logic Configuration ---
        self.whale_event_reaction = self.params.get('whale_event_reaction', 'evade')

        # Backward compatibility for use_abyssal_override
        if 'abyssal_vision_mode' in self.params:
            self.abyssal_vision_mode = self.params['abyssal_vision_mode']
        elif 'use_abyssal_override' in self.params:
            self.abyssal_vision_mode = 'absolute_override' if self.params['use_abyssal_override'] else 'off'
        else:
            self.abyssal_vision_mode = 'absolute_override'

        logger.debug(f"{__name__}.ConfluenceStrategy.__init__ completed. Secondary RSI Limits: {self.secondary_rsi_oversold}/{self.secondary_rsi_overbought}. Logic: Whale={self.whale_event_reaction}, Abyssal={self.abyssal_vision_mode}")

    def _check_timeframe_alignment(self, market_context: MarketDataContext, primary_decision: str) -> bool:
        """
        Checks if the secondary and tertiary timeframes align with the primary decision.
        Returns True if aligned, False if divergent (veto).

        Logic:
        - If LONG: Secondary timeframe RSI must NOT be Overbought (>threshold) and Trend should not be strongly bearish.
        - If SHORT: Secondary timeframe RSI must NOT be Oversold (<threshold) and Trend should not be strongly bullish.
        """
        if primary_decision == "NEUTRAL":
            return True

        secondary_price = market_context.get_secondary_price()
        if not secondary_price:
            logger.debug("No secondary timeframe data available. Skipping alignment check.")
            return True

        df_sec = market_context.secondary_df
        if df_sec is None or df_sec.empty:
             return True

        # Extract Secondary RSI
        # Column name might vary slightly depending on length, pandas-ta default is RSI_14
        rsi_col = 'RSI_14'
        if rsi_col not in df_sec.columns:
            # Try to find any RSI column
            rsi_cols = [c for c in df_sec.columns if c.startswith('RSI')]
            if rsi_cols:
                rsi_col = rsi_cols[0]
            else:
                logger.warning("RSI not found in secondary timeframe. Skipping alignment check.")
                return True

        sec_rsi = df_sec[rsi_col].iloc[-1]

        logger.info(f"Checking Timeframe Alignment. Primary: {primary_decision}. Secondary RSI: {sec_rsi:.2f}")

        if primary_decision == "LONG":
            # If Secondary RSI is Overbought, it's risky to enter Long
            if sec_rsi > self.secondary_rsi_overbought:
                logger.info(f"TIMEFRAME VETO: Secondary RSI ({sec_rsi:.2f}) is Overbought (>{self.secondary_rsi_overbought}). Aborting LONG.")
                return False

        elif primary_decision == "SHORT":
            # If Secondary RSI is Oversold, it's risky to enter Short
            if sec_rsi < self.secondary_rsi_oversold:
                logger.info(f"TIMEFRAME VETO: Secondary RSI ({sec_rsi:.2f}) is Oversold (<{self.secondary_rsi_oversold}). Aborting SHORT.")
                return False

        return True

    def analyze(self, market_data: dict, market_context: MarketDataContext = None) -> str:
        """
        Calculates a final confluence score from all layer signals and
        returns a final trading signal ('LONG', 'SHORT', 'NEUTRAL').
        """
        logger.debug(f"Executing {__name__}.analyze...")

        # --- Logic Switches (Adaptive Strategy) ---
        use_volatility_filter = self.params.get('use_volatility_filter', 1)
        # use_abyssal_override is deprecated, using self.abyssal_vision_mode
        use_echo_signal = self.params.get('use_echo_signal', 1)
        use_sentiment_frenzy = self.params.get('use_sentiment_frenzy', 1)
        use_ecosystem_veto = self.params.get('use_ecosystem_veto', 1)
        use_timeframe_alignment = self.params.get('use_timeframe_alignment', 1)

        # --- Whale Evasion Protocol (Survival Instinct) ---
        # If whales are fighting (Turbulence), we flee... or ignore, depending on evolved logic.
        whale_signal = market_data.get('whale_alert', 0)
        if whale_signal == -2.0:
            if self.whale_event_reaction == 'evade':
                logger.warning("WHALE EVASION PROTOCOL: Massive turbulence detected (Signal -2.0). Aborting ALL trading.")
                logger.debug(f"{__name__}.analyze completed. Result: NEUTRAL (EVASION)")
                return 'NEUTRAL'
            elif self.whale_event_reaction == 'ignore':
                logger.info("WHALE EVASION PROTOCOL: Turbulence ignored by adaptive logic. Proceeding with caution.")
                # We do NOT return NEUTRAL. The -2.0 signal might still weigh down the score if the weight is high.
            else:
                logger.warning(f"Unknown whale reaction mode '{self.whale_event_reaction}'. Defaulting to evade.")
                return 'NEUTRAL'

        # --- Volatility Filter ---
        if use_volatility_filter and market_data.get('volatility', 1) == 0:
            logger.info("Volatility filter activated. Market conditions unfavorable. Decision: NEUTRAL.")
            logger.debug(f"{__name__}.analyze completed. Result: NEUTRAL")
            return 'NEUTRAL'

        # --- Abyssal Vision Logic ---
        microstructure_signal = market_data.get('microstructure', 0)
        abyssal_booster = 0.0

        if self.abyssal_vision_mode == 'absolute_override':
            # If the microstructure sense detects a clear, actionable wall, it has absolute authority.
            if microstructure_signal == 1:
                logger.info("ABYSSAL VISION OVERRIDE: Strong support wall detected. Forcing LONG decision.")
                return 'LONG'
            if microstructure_signal == -1:
                logger.info("ABYSSAL VISION OVERRIDE: Strong resistance wall detected. Forcing SHORT decision.")
                return 'SHORT'
        elif self.abyssal_vision_mode == 'booster':
            # Add a bonus to the score instead of forcing it
            if microstructure_signal == 1:
                abyssal_booster = 0.5
                logger.info("ABYSSAL VISION BOOSTER: Support wall detected. Adding +0.5 to score.")
            elif microstructure_signal == -1:
                abyssal_booster = -0.5
                logger.info("ABYSSAL VISION BOOSTER: Resistance wall detected. Subtracting 0.5 from score.")

        # --- Generate Echo Signal ---
        if use_echo_signal:
            logger.debug("Generating echo signal...")
            market_regime = market_data.get('market_regime')
            market_data['echo'] = self.echo_analyzer.generate_signal(market_data, regime=market_regime)
            logger.info(f"Echo signal generated: {market_data['echo']} (Regime: {market_regime})")
        else:
            logger.debug("Echo signal disabled by adaptive strategy.")
            market_data['echo'] = 0

        # --- Generate Ecosystem Signal ---
        if 'ecosystem' not in market_data:
            logger.debug("Generating ecosystem signal via Analyzer...")
            if self.ecosystem_analyzer:
                market_data['ecosystem'] = self.ecosystem_analyzer.generate_signal()
            else:
                market_data['ecosystem'] = 0
        logger.info(f"Ecosystem signal: {market_data['ecosystem']}")

        # --- Dynamic Weight Adjustment for Sentiment Frenzy ---
        local_weights = self.weights.copy()
        sentiment_data = market_data.get('sentiment', {'frenzy_mode_active': False})

        if use_sentiment_frenzy and isinstance(sentiment_data, dict) and sentiment_data.get('frenzy_mode_active', False):
            config = ConfigManager()
            frenzy_multiplier = config.get_sentiment_config().get("frenzy_multiplier", 1.5)
            original_weight = local_weights.get('sentiment', 0)
            amplified_weight = original_weight * frenzy_multiplier
            local_weights['sentiment'] = amplified_weight
            logger.info(f"SENTIMENT FRENZY DETECTED! Amplifying sentiment weight from {original_weight} to {amplified_weight}")

        # --- Score Calculation ---
        logger.debug("Calculating final score...")
        score = 0.0
        directional_layers = [k for k in local_weights.keys() if k != 'volatility']

        for layer in directional_layers:
            if layer == 'sentiment':
                signal = sentiment_data.get('signal', 0) if isinstance(sentiment_data, dict) else sentiment_data
            else:
                signal = market_data.get(layer, 0)

            signal = signal if isinstance(signal, (int, float)) else 0
            weight = local_weights.get(layer, 1.0)
            score += signal * weight
            logger.debug(f"Layer '{layer}': signal={signal}, weight={weight}, cumulative_score={score}")

        total_weight = sum(local_weights.get(layer, 1.0) for layer in directional_layers)
        if total_weight == 0:
            logger.warning("Total weight for directional layers is zero. Returning NEUTRAL.")
            logger.debug(f"{__name__}.analyze completed. Result: NEUTRAL")
            return 'NEUTRAL'

        # --- Ecosystem Veto ---
        if use_ecosystem_veto and market_data.get('ecosystem') == -1:
            penalty = total_weight
            score -= penalty
            logger.info(f"ECOSYSTEM VETO: Divergence detected. Penalizing score by {penalty}. New score: {score}")

        normalized_score = (score / total_weight) + abyssal_booster
        logger.info(f"Final score: {score}, Total weight: {total_weight}, Booster: {abyssal_booster}, Normalized score: {normalized_score:.4f}")

        # --- Fear & Greed Threshold Adjustment ---
        fear_greed_signal = market_data.get('fear_greed', 0)
        adjusted_threshold = self.base_confluence_threshold
        if fear_greed_signal == 1:
            adjusted_threshold = self.base_confluence_threshold * (1 - self.fng_aggression_factor)
            logger.info(f"F&G MODULATOR: Extreme Fear detected. Threshold relaxed to {adjusted_threshold:.4f}")
        elif fear_greed_signal == -1:
            adjusted_threshold = self.base_confluence_threshold * (1 + self.fng_aggression_factor)
            logger.info(f"F&G MODULATOR: Extreme Greed detected. Threshold tightened to {adjusted_threshold:.4f}")

        if normalized_score >= adjusted_threshold:
            result = 'LONG'
        elif normalized_score <= -adjusted_threshold:
            result = 'SHORT'
        else:
            result = 'NEUTRAL'

        # --- Multi-Timeframe Alignment Check (New Layer) ---
        if result != "NEUTRAL" and market_context:
            if use_timeframe_alignment:
                if not self._check_timeframe_alignment(market_context, result):
                    logger.info(f"TIMEFRAME ALIGNMENT FAILED. Downgrading decision from {result} to NEUTRAL.")
                    result = "NEUTRAL"

        logger.debug(f"{__name__}.analyze completed. Result: {result}")
        return result
