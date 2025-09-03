import json
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)

CONFIG_FILE_PATH = 'config.json'

class ConfigManager:
    """
    Manages loading, accessing, and saving the application's configuration.
    """
    def __init__(self, config_path=CONFIG_FILE_PATH):
        logger.debug(f"Executing {__name__}.ConfigManager.__init__...")
        self.config_path = config_path
        self.config = self._load_config()
        logger.debug(f"{__name__}.ConfigManager.__init__ completed.")

    def _load_config(self) -> dict:
        """Loads the entire configuration file."""
        logger.debug(f"Executing {__name__}._load_config...")
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
                logger.debug(f"{__name__}._load_config completed successfully.")
                return config
        except (FileNotFoundError, json.JSONDecodeError):
            logger.warning("Config file not found or invalid. Using default values.")
            return self._get_default_config()

    def _get_default_config(self) -> dict:
        """Returns the default configuration dictionary."""
        logger.debug(f"Executing {__name__}._get_default_config...")
        config = {
            "target_pair": "XBTUSD",
            "paper_trading_mode": True,
            "cycle_interval_seconds": 3600,
            "confluence_threshold": 0.7,
            "learning_rate": 0.05,
            "weights": {
                "narrative": 1.0,
                "technical": 1.0,
                "sentiment": 1.0,
                "derivatives": 1.0,
                "microstructure": 1.0
            }
        }
        logger.debug(f"{__name__}._get_default_config completed.")
        return config

    def get_target_slug(self) -> str:
        """Returns the target asset slug for Santiment."""
        return self.config.get('target_slug', 'bitcoin')

    def get_target_cashtag(self) -> str:
        """Returns the target asset cashtag for Twitter (e.g., '$BTC')."""
        return self.config.get('target_cashtag', '$BTC')

    def get_full_cycle_interval(self) -> int:
        """Returns the interval in seconds between full analysis cycles."""
        return self.config.get('full_cycle_interval_seconds', 7200)

    def is_light_cycle_enabled(self) -> bool:
        """Checks if the light cycle is enabled."""
        return self.config.get('light_cycle_enabled', False)

    def get_light_cycles_per_full_cycle(self) -> int:
        """Returns the number of light cycles to run per full cycle."""
        return self.config.get('light_cycles_per_full_cycle', 10)

    def get_light_cycle_interval(self) -> int:
        """Returns the interval in seconds between light analysis cycles."""
        return self.config.get('light_cycle_interval_seconds', 360)

    def is_paper_trading_mode(self) -> bool:
        """Checks if paper trading mode is active. Defaults to True (safe mode)."""
        return self.config.get('paper_trading_mode', True)

    def get_mexc_recv_window(self) -> int:
        """Returns the MEXC API recvWindow value."""
        return self.config.get('mexc_recv_window', 5000)

    def get_weights_for_regime(self, regime: str) -> dict:
        """
        Returns the weights for the analysis layers for a specific regime.
        """
        logger.debug(f"Executing {__name__}.get_weights_for_regime for regime '{regime}'...")
        all_weights = self.config.get('weights', {})
        if regime not in all_weights:
            logger.warning(f"Weights for regime '{regime}' not found in config. Returning default weights.")

        default_weights = { "technical": 1.0, "sentiment": 1.0, "derivatives": 1.0, "onchain": 1.0, "volatility": 1.0, "echo": 0.0 }
        weights = all_weights.get(regime, default_weights)
        logger.debug(f"{__name__}.get_weights_for_regime completed.")
        return weights

    def get_learning_rate(self) -> float:
        """Returns the learning rate for the optimizer."""
        return self.config.get('learning_rate', 0.05)

    def get_confluence_threshold(self) -> float:
        """Returns the confluence score threshold for making a trade."""
        return self.config.get('confluence_threshold', 0.7)

    def get_echo_similarity_threshold(self) -> float:
        """Returns the similarity threshold for the Echo sense."""
        return self.config.get('echo_similarity_threshold', 0.8)

    def get_symbol_mapping(self) -> dict:
        """Returns the asset symbol mapping."""
        return self.config.get('asset_mapping', {})

    def get_bybit_symbol(self, slug: str) -> str:
        """
        Gets the Bybit symbol for a given asset slug.
        Handles both new (dict) and old (str) config formats.
        """
        asset_map = self.get_symbol_mapping()
        slug_map = asset_map.get(slug)
        if isinstance(slug_map, dict):
            return slug_map.get('bybit', 'BTCUSDT')
        # Fallback for old format or if slug is missing
        return slug_map if isinstance(slug_map, str) else 'BTCUSDT'

    def get_mexc_symbol(self, slug: str) -> str:
        """
        Gets the MEXC symbol for a given asset slug.
        Handles both new (dict) and old (str) config formats.
        """
        asset_map = self.get_symbol_mapping()
        slug_map = asset_map.get(slug)
        if isinstance(slug_map, dict):
            return slug_map.get('mexc', 'BTCUSDT')
        # Fallback for old format or if slug is missing
        return slug_map if isinstance(slug_map, str) else 'BTCUSDT'

    def get_stocktwits_symbol(self, slug: str) -> str:
        """
        Gets the Stocktwits symbol for a given asset slug.
        Stocktwits uses a ".X" suffix for crypto (e.g., "BTC.X").
        """
        asset_map = self.get_symbol_mapping()
        slug_map = asset_map.get(slug)
        if isinstance(slug_map, dict):
            return slug_map.get('stocktwits', 'BTC.X')
        return 'BTC.X' # Default fallback

    def get_strategy_config(self) -> dict:
        """Returns the strategy configuration."""
        return self.config.get('strategy', {})

    def get_ecosystem_params(self) -> dict:
        """Returns the ecosystem analysis parameters dictionary."""
        return self.config.get('ecosystem', {})

    def get_database_path(self) -> str:
        """Returns the path to the main application database."""
        if 'database_path' not in self.config:
            logger.warning("'database_path' not found in config. Returning default value 'tiburon_lair.db'.")
        return self.config.get('database_path', 'tiburon_lair.db')

    def get_risk_pct(self) -> float:
        """Returns the risk percentage per trade."""
        return self.config.get('risk_per_trade_pct', 0.01)

    def get_sentiment_fusion_weights(self) -> dict:
        """Returns the fusion weights for sentiment analysis."""
        if 'sentiment_fusion_weights' not in self.config:
            logger.warning("'sentiment_fusion_weights' not found in config. Returning default value.")
        return self.config.get('sentiment_fusion_weights', {'santiment': 0.5, 'vader': 0.5})

    def get_sentiment_frenzy_threshold(self) -> float:
        """Returns the threshold for sentiment frenzy mode."""
        if 'sentiment_frenzy_threshold' not in self.config:
            logger.warning("'sentiment_frenzy_threshold' not in config. Returning default value 3.0.")
        return self.config.get('sentiment_frenzy_threshold', 3.0)

    def get_sentiment_frenzy_multiplier(self) -> float:
        """Returns the multiplier for sentiment frenzy mode."""
        if 'sentiment_frenzy_multiplier' not in self.config:
            logger.warning("'sentiment_frenzy_multiplier' not in config. Returning default value 1.0.")
        return self.config.get('sentiment_frenzy_multiplier', 1.0)

    def get_fng_aggression_factor(self) -> float:
        """Returns the Fear & Greed aggression factor."""
        # Defaults to 0.1 (a 10% adjustment on the threshold)
        return self.config.get('fng_aggression_factor', 0.1)

    def get_sentiment_baseline_window(self) -> int:
        """Returns the historical window size for the sentiment baseline calculation."""
        return self.config.get('sentiment_baseline_window', 200)

    def get_extreme_sentiment_threshold(self) -> float:
        """Returns the extreme sentiment threshold."""
        return self.config.get('EXTREME_SENTIMENT_THRESHOLD', 0.5)

    def get_volatility_min_threshold(self) -> float:
        """Returns the minimum volatility threshold in percent."""
        if 'volatility_min_threshold_pct' not in self.config:
            logger.warning("'volatility_min_threshold_pct' not found in config. Returning default value 0.5.")
        return self.config.get('volatility_min_threshold_pct', 0.5)

    def get_volatility_max_threshold(self) -> float:
        """Returns the maximum volatility threshold in percent."""
        if 'volatility_max_threshold_pct' not in self.config:
            logger.warning("'volatility_max_threshold_pct' not found in config. Returning default value 5.0.")
        return self.config.get('volatility_max_threshold_pct', 5.0)

    def get_stop_loss_pct(self) -> float:
        """Returns the stop loss percentage."""
        return self.config.get('stop_loss_pct', 0.02)

    def get_take_profit_pct(self) -> float:
        """Returns the take profit percentage."""
        return self.config.get('take_profit_pct', 0.04)

    def get_optimized_parameters_for_regime(self, regime: str) -> dict:
        """
        Returns the optimized strategy parameters for a given market regime.
        """
        all_params = self.config.get('optimized_parameters', {})
        if regime not in all_params:
            logger.warning(f"Optimized parameters for regime '{regime}' not found in config. Returning default parameters.")

        default_params = {
            'rsi_len': 14,
            'sma_len': 50,
            'bband_len': 20,
            'confluence_n_signals': 2
        }
        return all_params.get(regime, default_params)

    def _save_config(self):
        """Saves the current in-memory config to the JSON file."""
        logger.debug(f"Executing {__name__}._save_config...")
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=4)
            logger.debug(f"{__name__}._save_config completed successfully.")
        except IOError as e:
            logger.error(f"Error saving config file: {e}", exc_info=True)

    def save_weights(self, regime: str, new_weights: dict):
        """
        Updates the weights for a specific regime and saves the config file.
        """
        logger.debug(f"Executing {__name__}.save_weights for regime '{regime}'...")
        if 'weights' not in self.config:
            self.config['weights'] = {}
        if regime not in self.config['weights']:
            self.config['weights'][regime] = {}

        self.config['weights'][regime] = new_weights
        self._save_config()
        logger.debug(f"{__name__}.save_weights completed.")
