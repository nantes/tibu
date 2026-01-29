import logging
import numpy as np
import pandas as pd
from src.config.manager import ConfigManager
from src.data.price_fetcher import get_price_history
from src.data.macro_fetcher import get_macro_history

logger = logging.getLogger(__name__)

class EcosystemAnalyzer:
    """
    Analyzes the correlation between the main asset and a basket of context assets.
    """
    def __init__(self):
        logger.debug("Initializing EcosystemAnalyzer...")
        self.config = ConfigManager()

        # Get ecosystem parameters from config
        ecosystem_params = self.config.get_ecosystem_params()
        if ecosystem_params is None:
            ecosystem_params = {}
        self.context_assets = ecosystem_params.get('context_assets', [])
        self.correlation_threshold = ecosystem_params.get('correlation_threshold', 0.7)
        self.divergence_threshold = ecosystem_params.get('divergence_threshold', -0.5)
        self.history_limit = ecosystem_params.get('history_limit', 100)
        self.history_interval = ecosystem_params.get('history_interval', '1h')

        # Get asset mapping from config
        self.asset_mapping = self.config.get_symbol_mapping()


    def generate_signal(self, target_slug: str = None) -> int:
        """
        Generates the ecosystem signal (+1, -1, 0) based on correlation.

        :param target_slug: The slug of the asset to analyze (e.g. 'bitcoin').
        :return: 1 for correlation, -1 for divergence, 0 for neutral.
        """
        # Backward compatibility
        if not target_slug:
            target_slug = self.config.get_target_slug()

        main_asset_symbol = self.asset_mapping.get(target_slug, {}).get('mexc')

        logger.debug(f"Generating ecosystem signal for {main_asset_symbol}...")
        if not self.context_assets or not main_asset_symbol:
            logger.warning("No context assets or main asset defined. Skipping ecosystem analysis.")
            return 0

        try:
            main_asset_history = get_price_history(main_asset_symbol, self.history_interval, self.history_limit)
            if main_asset_history.empty:
                logger.error(f"Could not fetch price history for main asset {main_asset_symbol}.")
                return 0

            correlations = []
            for asset_symbol in self.context_assets:
                # Avoid self-correlation
                if asset_symbol == main_asset_symbol:
                    continue

                # Detect if asset is macro (starts with ^ or is DX-Y.NYB)
                is_macro = asset_symbol.startswith('^') or 'DX-Y' in asset_symbol

                if is_macro:
                    # Fetch macro history
                    context_asset_history = get_macro_history(asset_symbol, period='1mo', interval=self.history_interval)
                else:
                    context_asset_history = get_price_history(asset_symbol, self.history_interval, self.history_limit)

                if context_asset_history.empty:
                    logger.warning(f"Could not fetch price history for context asset {asset_symbol}. Skipping.")
                    continue

                # Align timeframes using intersection of DatetimeIndex (handles 24/7 vs M-F differences correctly)
                common_index = main_asset_history.index.intersection(context_asset_history.index)

                if common_index.empty:
                    logger.warning(f"No overlapping timestamps found between {main_asset_symbol} and {asset_symbol}.")
                    continue

                # Calculate correlation on overlapping data
                correlation = main_asset_history.loc[common_index].corr(context_asset_history.loc[common_index])

                if not np.isnan(correlation):
                    # Inversion Logic for DXY
                    if 'DX-Y' in asset_symbol:
                        # Invert correlation:
                        # Normal state: DXY Up -> Crypto Down (Neg Corr). Inverted -> Positive Score (Bullish environment).
                        # Anomalous state: DXY Up -> Crypto Up (Pos Corr). Inverted -> Negative Score (Risk OFF/Chaos).
                        logger.debug(f"Inverting correlation for {asset_symbol}. Raw: {correlation:.4f}")
                        correlation = -correlation

                    correlations.append(correlation)
                    logger.debug(f"Correlation between {main_asset_symbol} and {asset_symbol}: {correlation:.4f}")

            if not correlations:
                logger.warning("No valid correlations could be calculated.")
                return 0

            avg_correlation = np.mean(correlations)
            logger.info(f"Average ecosystem correlation: {avg_correlation:.4f}")

            if avg_correlation >= self.correlation_threshold:
                logger.info("Ecosystem signal: +1 (Strong Correlation)")
                return 1
            elif avg_correlation <= self.divergence_threshold:
                logger.info("Ecosystem signal: -1 (Divergence)")
                return -1
            else:
                logger.info("Ecosystem signal: 0 (Neutral)")
                return 0

        except Exception as e:
            logger.error(f"Error generating ecosystem signal: {e}", exc_info=True)
            return 0
