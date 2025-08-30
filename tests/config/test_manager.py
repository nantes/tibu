import unittest
from unittest.mock import patch, mock_open
import json
from src.config.manager import ConfigManager

class TestConfigManager(unittest.TestCase):

    def setUp(self):
        """Set up a mock config for all tests."""
        self.mock_config_data = {
            "target_slug": "ethereum",
            "target_cashtag": "$ETH",
            "paper_trading_mode": False,
            "full_cycle_interval_seconds": 1800,
            "light_cycle_enabled": True,
            "light_cycles_per_full_cycle": 5,
            "light_cycle_interval_seconds": 300,
            "learning_rate": 0.1,
            "risk_per_trade_pct": 0.02,
            "weights": {
                "Uptrend": {"technical": 1.1, "sentiment": 1.2},
                "Downtrend": {"technical": 0.8, "sentiment": 0.9}
            },
            "sentiment_fusion_weights": {"santiment": 0.7, "vader": 0.3},
            "EXTREME_SENTIMENT_THRESHOLD": 0.6,
            "sentiment_frenzy_threshold": 2.5,
            "sentiment_frenzy_multiplier": 2.0,
            "volatility_min_threshold_pct": 1.0,
            "volatility_max_threshold_pct": 4.0,
            "confluence_threshold": 0.8,
            "echo_similarity_threshold": 0.9,
            "optimized_parameters": {
                "Uptrend": {"rsi_len": 12, "sma_len": 45},
                "Downtrend": {"rsi_len": 18, "sma_len": 60}
            }
        }
        self.mock_config_json = json.dumps(self.mock_config_data)

    def test_load_config_success(self):
        """Test successful loading of a config file."""
        with patch('builtins.open', mock_open(read_data=self.mock_config_json)):
            manager = ConfigManager()
            self.assertEqual(manager.get_target_slug(), "ethereum")
            self.assertEqual(manager.get_target_cashtag(), "$ETH")
            self.assertEqual(manager.is_paper_trading_mode(), False)
            self.assertEqual(manager.get_full_cycle_interval(), 1800)
            self.assertEqual(manager.get_light_cycle_interval(), 300)
            self.assertEqual(manager.get_confluence_threshold(), 0.8)
            self.assertEqual(manager.get_echo_similarity_threshold(), 0.9)


    def test_load_config_file_not_found(self):
        """Test that default values are used when config file is not found."""
        with patch('builtins.open', side_effect=FileNotFoundError):
            manager = ConfigManager()
            # Assert that some default values are loaded
            self.assertEqual(manager.get_target_slug(), "bitcoin")
            self.assertTrue(manager.is_paper_trading_mode())
            self.assertEqual(manager.get_full_cycle_interval(), 7200)
            self.assertEqual(manager.get_light_cycle_interval(), 360)
            self.assertEqual(manager.get_confluence_threshold(), 0.7)
            self.assertEqual(manager.get_echo_similarity_threshold(), 0.8)


    def test_getters_with_missing_keys(self):
        """Test that getters return default values if keys are missing from config."""
        mock_data = json.dumps({})
        with patch('builtins.open', mock_open(read_data=mock_data)):
            manager = ConfigManager()
            self.assertEqual(manager.get_target_cashtag(), "$BTC") # Test default value
            self.assertEqual(manager.get_sentiment_frenzy_threshold(), 3.0)
            self.assertEqual(manager.get_sentiment_frenzy_multiplier(), 1.0)
            self.assertEqual(manager.get_volatility_min_threshold(), 0.5)
            self.assertEqual(manager.get_volatility_max_threshold(), 5.0)

            default_weights = { "technical": 1.0, "sentiment": 1.0, "derivatives": 1.0, "onchain": 1.0, "volatility": 1.0, "echo": 0.0 }
            self.assertEqual(manager.get_weights_for_regime("AnyRegime"), default_weights)

            default_params = { 'rsi_len': 14, 'sma_len': 50, 'bband_len': 20, 'confluence_n_signals': 2 }
            self.assertEqual(manager.get_optimized_parameters_for_regime("AnyRegime"), default_params)

    def test_get_weights_for_regime(self):
        """Test that get_weights_for_regime returns the correct weights for a given regime."""
        with patch('builtins.open', mock_open(read_data=self.mock_config_json)):
            manager = ConfigManager()
            uptrend_weights = manager.get_weights_for_regime(regime="Uptrend")
            self.assertEqual(uptrend_weights, {"technical": 1.1, "sentiment": 1.2})

    def test_get_optimized_parameters_for_regime(self):
        """Test getting optimized parameters for a given regime."""
        with patch('builtins.open', mock_open(read_data=self.mock_config_json)):
            manager = ConfigManager()
            uptrend_params = manager.get_optimized_parameters_for_regime("Uptrend")
            self.assertEqual(uptrend_params, {"rsi_len": 12, "sma_len": 45})

    def test_frenzy_and_volatility_getters(self):
        """Test the getters for frenzy mode and volatility."""
        with patch('builtins.open', mock_open(read_data=self.mock_config_json)):
            manager = ConfigManager()
            self.assertEqual(manager.get_sentiment_frenzy_threshold(), 2.5)
            self.assertEqual(manager.get_sentiment_frenzy_multiplier(), 2.0)
            self.assertEqual(manager.get_volatility_min_threshold(), 1.0)
            self.assertEqual(manager.get_volatility_max_threshold(), 4.0)


if __name__ == '__main__':
    unittest.main()


class TestSymbolGetters(unittest.TestCase):

    def test_get_symbols_with_new_config_format(self):
        """Test symbol getters with the new nested dictionary format."""
        mock_config = {
            "asset_mapping": {
                "bitcoin": {
                    "mexc": "BTCUSDT_MEXC",
                    "bybit": "BTCUSDT_BYBIT"
                },
                "ethereum": {
                    "mexc": "ETHUSDT_MEXC",
                    "bybit": "ETHUSDT_BYBIT"
                }
            }
        }
        with patch('builtins.open', mock_open(read_data=json.dumps(mock_config))):
            manager = ConfigManager()
            self.assertEqual(manager.get_bybit_symbol("bitcoin"), "BTCUSDT_BYBIT")
            self.assertEqual(manager.get_mexc_symbol("bitcoin"), "BTCUSDT_MEXC")
            self.assertEqual(manager.get_bybit_symbol("ethereum"), "ETHUSDT_BYBIT")
            self.assertEqual(manager.get_mexc_symbol("ethereum"), "ETHUSDT_MEXC")
            # Test fallback for unknown slug
            self.assertEqual(manager.get_bybit_symbol("solana"), "BTCUSDT")

    def test_get_symbols_with_old_config_format(self):
        """Test symbol getters with the old flat string format for backward compatibility."""
        mock_config = {
            "asset_mapping": {
                "bitcoin": "BTCUSDT_OLD",
                "ethereum": "ETHUSDT_OLD"
            }
        }
        with patch('builtins.open', mock_open(read_data=json.dumps(mock_config))):
            manager = ConfigManager()
            # The getters should return the string value as a fallback
            self.assertEqual(manager.get_bybit_symbol("bitcoin"), "BTCUSDT_OLD")
            self.assertEqual(manager.get_mexc_symbol("bitcoin"), "BTCUSDT_OLD")
            self.assertEqual(manager.get_bybit_symbol("ethereum"), "ETHUSDT_OLD")
            self.assertEqual(manager.get_mexc_symbol("ethereum"), "ETHUSDT_OLD")
