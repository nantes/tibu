import unittest
from unittest.mock import patch, mock_open
import json
from src.config.manager import ConfigManager

class TestConfigManager(unittest.TestCase):

    def setUp(self):
        """Set up a mock config for all tests."""
        self.mock_config_data = {
            "target_slug": "ethereum",
            "paper_trading_mode": True,
            "full_cycle_interval_seconds": 1800,
            "light_cycle_interval_seconds": 300,
            "echo_similarity_threshold": 0.9,
            "weights": {
                "Uptrend": {"technical": 1.1, "sentiment": 1.2},
                "Downtrend": {"technical": 0.8, "sentiment": 0.9}
            },
             "asset_mapping": {
                "ethereum": {
                    "cashtag": "$ETH"
                }
            }
        }
        self.mock_config_json = json.dumps(self.mock_config_data)

    def test_load_config_success(self):
        """Test successful loading of a config file."""
        with patch('builtins.open', mock_open(read_data=self.mock_config_json)):
            # We need to reset the singleton instance to ensure our mock is used
            ConfigManager._instance = None
            ConfigManager._config = None
            manager = ConfigManager()
            self.assertEqual(manager.get_target_slug(), "ethereum")
            self.assertEqual(manager.get_target_cashtag(), "$ETH")
            self.assertEqual(manager.is_paper_trading_mode(), True)
            self.assertEqual(manager.get_full_cycle_interval(), 1800)
            self.assertEqual(manager.get_light_cycle_interval(), 300)
            self.assertEqual(manager.get_echo_similarity_threshold(), 0.9)

    def test_load_config_file_not_found(self):
        """Test that default values are used when config file is not found."""
        with patch('builtins.open', side_effect=FileNotFoundError):
            # Reset singleton for this test case
            ConfigManager._instance = None
            ConfigManager._config = None
            # This will raise an error, which is the expected behavior now
            with self.assertRaises(Exception):
                ConfigManager()

    def test_getters_with_missing_keys(self):
        """Test that getters return default values if keys are missing from config."""
        mock_data = json.dumps({})
        with patch('builtins.open', mock_open(read_data=mock_data)):
            ConfigManager._instance = None
            ConfigManager._config = None
            manager = ConfigManager()
            self.assertEqual(manager.get_target_cashtag(), "$") # Default is based on empty slug
            self.assertEqual(manager.get_volatility_min_threshold(), 0.005)
            self.assertEqual(manager.get_volatility_max_threshold(), 0.05)
            self.assertEqual(manager.get_weights_for_regime("AnyRegime"), {})

    def test_get_weights_for_regime(self):
        """Test that get_weights_for_regime returns the correct weights for a given regime."""
        with patch('builtins.open', mock_open(read_data=self.mock_config_json)):
            ConfigManager._instance = None
            ConfigManager._config = None
            manager = ConfigManager()
            uptrend_weights = manager.get_weights_for_regime(regime="Uptrend")
            self.assertEqual(uptrend_weights, {"technical": 1.1, "sentiment": 1.2})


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
            ConfigManager._instance = None
            ConfigManager._config = None
            manager = ConfigManager()
            self.assertEqual(manager.get_bybit_symbol("bitcoin"), "BTCUSDT_BYBIT")
            self.assertEqual(manager.get_mexc_symbol("bitcoin"), "BTCUSDT_MEXC")
            self.assertEqual(manager.get_bybit_symbol("ethereum"), "ETHUSDT_BYBIT")
            self.assertEqual(manager.get_mexc_symbol("ethereum"), "ETHUSDT_MEXC")
            self.assertIsNone(manager.get_bybit_symbol("solana"))

    def test_get_mexc_symbol_fallback(self):
        """Test that get_mexc_symbol provides a default value."""
        mock_config = {
             "asset_mapping": {
                "bitcoin": {
                    "bybit": "BTCUSDT_BYBIT"
                }
            }
        }
        with patch('builtins.open', mock_open(read_data=json.dumps(mock_config))):
            ConfigManager._instance = None
            ConfigManager._config = None
            manager = ConfigManager()
            self.assertEqual(manager.get_mexc_symbol("bitcoin"), "BITCOINUSDT")
