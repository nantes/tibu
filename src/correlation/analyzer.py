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
        self.macro_assets = ecosystem_params.get('macro_assets', [])
        self.correlation_threshold = ecosystem_params.get('correlation_threshold', 0.7)
        self.divergence_threshold = ecosystem_params.get('divergence_threshold', -0.5)
        self.history_limit = ecosystem_params.get('history_limit', 100)
        self.history_interval = ecosystem_params.get('history_interval', '1h')

        # Get main asset symbol from config
        self.main_asset_slug = self.config.get_target_slug()
        asset_mapping = self.config.get_symbol_mapping()
        # Assuming 'mexc' as the primary exchange for symbol mapping, this could be made configurable
        self.main_asset_symbol = asset_mapping.get(self.main_asset_slug, {}).get('mexc')


    def generate_signal(self) -> int:
        """
        Generates the ecosystem signal (+1, -1, 0) based on correlation.

        :return: 1 for correlation, -1 for divergence, 0 for neutral.
        """
        logger.debug(f"Generating ecosystem signal for {self.main_asset_symbol}...")
        if (not self.context_assets and not self.macro_assets) or not self.main_asset_symbol:
            logger.warning("No context/macro assets or main asset defined in config. Skipping ecosystem analysis.")
            return 0

        try:
            main_asset_history = get_price_history(self.main_asset_symbol, self.history_interval, self.history_limit)
            if main_asset_history.empty:
                logger.error(f"Could not fetch price history for main asset {self.main_asset_symbol}.")
                return 0

            correlations = []

            # Analyze Context Assets (Crypto)
            for asset_symbol in self.context_assets:
                context_asset_history = get_price_history(asset_symbol, self.history_interval, self.history_limit)
                if context_asset_history.empty:
                    logger.warning(f"Could not fetch price history for context asset {asset_symbol}. Skipping.")
                    continue

                # Calculate correlation with index alignment (requires DatetimeIndex)
                correlation = main_asset_history.corr(context_asset_history)

                if not np.isnan(correlation):
                    correlations.append(correlation)
                    logger.debug(f"Correlation between {self.main_asset_symbol} and {asset_symbol}: {correlation:.4f}")

            # Analyze Macro Assets (Stocks/DXY)
            for asset_symbol in self.macro_assets:
                # Use a longer period to ensure overlap, but match interval
                macro_history = get_macro_history(asset_symbol, period='2y', interval=self.history_interval)
                if macro_history.empty:
                    logger.warning(f"Could not fetch macro history for {asset_symbol}. Skipping.")
                    continue

                correlation = main_asset_history.corr(macro_history)

                if not np.isnan(correlation):
                    # Invert DXY correlation (Bullish DXY usually means Bearish Crypto)
                    if 'DX-Y' in asset_symbol or 'DXY' in asset_symbol:
                        logger.debug(f"Inverting correlation for {asset_symbol} (DXY Logic)")
                        correlation *= -1

                    correlations.append(correlation)
                    logger.debug(f"Correlation between {self.main_asset_symbol} and {asset_symbol}: {correlation:.4f}")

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
