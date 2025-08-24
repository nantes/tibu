import unittest
from unittest.mock import patch, mock_open
import json
from src.config.manager import ConfigManager

class TestConfigManager(unittest.TestCase):

    def setUp(self):
        """Set up a mock config for all tests."""
        self.mock_config_data = {
            "target_slug": "ethereum",
            "paper_trading_mode": False,
            "full_cycle_interval_seconds": 1800,
            "light_cycle_enabled": True,
            "light_cycles_per_full_cycle": 5,
            "light_cycle_interval_seconds": 300,
            "learning_rate": 0.1,
            "risk_per_trade_pct": 0.02,
            "weights": {"technical": 2.0},
            "sentiment_fusion_weights": {"santiment": 0.7, "vader": 0.3},
            "EXTREME_SENTIMENT_THRESHOLD": 0.6
        }
        self.mock_config_json = json.dumps(self.mock_config_data)

    def test_load_config_success(self):
        """Test successful loading of a config file."""
        with patch('builtins.open', mock_open(read_data=self.mock_config_json)):
            manager = ConfigManager()
            self.assertEqual(manager.get_target_slug(), "ethereum")
            self.assertEqual(manager.is_paper_trading_mode(), False)
            self.assertEqual(manager.get_full_cycle_interval(), 1800)
            self.assertEqual(manager.is_light_cycle_enabled(), True)
            self.assertEqual(manager.get_light_cycles_per_full_cycle(), 5)
            self.assertEqual(manager.get_light_cycle_interval(), 300)
            self.assertEqual(manager.get_learning_rate(), 0.1)
            self.assertEqual(manager.get_risk_pct(), 0.02)
            self.assertEqual(manager.get_weights(), {"technical": 2.0})

    def test_load_config_file_not_found(self):
        """Test that default values are used when config file is not found."""
        with patch('builtins.open', side_effect=FileNotFoundError):
            manager = ConfigManager()
            # Assert that some default values are loaded
            self.assertEqual(manager.get_target_slug(), "bitcoin")
            self.assertEqual(manager.is_paper_trading_mode(), True)
            self.assertEqual(manager.get_full_cycle_interval(), 7200)
            self.assertEqual(manager.is_light_cycle_enabled(), False)
            self.assertEqual(manager.get_light_cycles_per_full_cycle(), 10)
            self.assertEqual(manager.get_light_cycle_interval(), 360)
            self.assertEqual(manager.get_weights()['technical'], 1.0)

    def test_getters_with_missing_keys(self):
        """Test that getters return default values if keys are missing from config."""
        # Config data missing all keys
        mock_data = json.dumps({})
        with patch('builtins.open', mock_open(read_data=mock_data)):
            manager = ConfigManager()
            self.assertEqual(manager.get_target_slug(), "bitcoin")
            self.assertEqual(manager.is_paper_trading_mode(), True)
            self.assertEqual(manager.get_full_cycle_interval(), 7200)
            self.assertEqual(manager.is_light_cycle_enabled(), False)
            self.assertEqual(manager.get_light_cycles_per_full_cycle(), 10)
            self.assertEqual(manager.get_light_cycle_interval(), 360)
            self.assertEqual(manager.get_learning_rate(), 0.05)
            self.assertEqual(manager.get_risk_pct(), 0.01) # Default value
            # Test new getters for default values
            self.assertEqual(manager.get_sentiment_fusion_weights(), {'santiment': 0.5, 'vader': 0.5})
            self.assertEqual(manager.get_extreme_sentiment_threshold(), 0.5)

    def test_get_sentiment_fusion_config(self):
        """Test the new getters for sentiment fusion configuration."""
        with patch('builtins.open', mock_open(read_data=self.mock_config_json)):
            manager = ConfigManager()
            self.assertEqual(manager.get_sentiment_fusion_weights(), {"santiment": 0.7, "vader": 0.3})
            self.assertEqual(manager.get_extreme_sentiment_threshold(), 0.6)


    @patch('src.config.manager.json.dump')
    def test_save_weights_for_regime(self, mock_json_dump):
        """Test that new weights for a specific regime are correctly saved."""
        # Use a config with the new structure
        self.mock_config_data['weights'] = {
            "Uptrend": {"technical": 1.0, "sentiment": 1.0},
            "Downtrend": {"technical": 1.0, "sentiment": 1.0}
        }
        mock_config_json_regime = json.dumps(self.mock_config_data)

        with patch('builtins.open', mock_open(read_data=mock_config_json_regime)) as mock_file:
            manager = ConfigManager()

            # Define new weights for a regime and save them
            new_uptrend_weights = {"technical": 1.5, "sentiment": 0.8}
            manager.save_weights("Uptrend", new_uptrend_weights)

            # Check that json.dump was called correctly
            mock_file.assert_called_with(manager.config_path, 'w')

            # The first argument to dump should be the updated config object
            updated_config_data = self.mock_config_data.copy()
            updated_config_data['weights']['Uptrend'] = new_uptrend_weights

            self.assertTrue(mock_json_dump.called)
            self.assertEqual(mock_json_dump.call_args[0][0], updated_config_data)

    def test_get_weights_for_regime(self):
        """Test that get_weights returns the correct weights for a given regime."""
        self.mock_config_data['weights'] = {
            "Uptrend": {"technical": 1.1, "sentiment": 1.2},
            "Downtrend": {"technical": 0.8, "sentiment": 0.9}
        }
        mock_config_json_regime = json.dumps(self.mock_config_data)
        with patch('builtins.open', mock_open(read_data=mock_config_json_regime)):
            manager = ConfigManager()

            uptrend_weights = manager.get_weights(regime="Uptrend")
            self.assertEqual(uptrend_weights, {"technical": 1.1, "sentiment": 1.2})

            downtrend_weights = manager.get_weights(regime="Downtrend")
            self.assertEqual(downtrend_weights, {"technical": 0.8, "sentiment": 0.9})

            all_weights = manager.get_weights()
            self.assertEqual(all_weights, self.mock_config_data['weights'])

    def test_get_optimized_parameters(self):
        """Test getting optimized parameters for a given regime."""
        self.mock_config_data['optimized_parameters'] = {
            "Uptrend": {"rsi_len": 12, "sma_len": 45},
            "Downtrend": {"rsi_len": 18, "sma_len": 60}
        }
        mock_config_json_optimized = json.dumps(self.mock_config_data)
        with patch('builtins.open', mock_open(read_data=mock_config_json_optimized)):
            manager = ConfigManager()

            # Test getting params for an existing regime
            uptrend_params = manager.get_optimized_parameters("Uptrend")
            self.assertEqual(uptrend_params, {"rsi_len": 12, "sma_len": 45})

            # Test getting params for another existing regime
            downtrend_params = manager.get_optimized_parameters("Downtrend")
            self.assertEqual(downtrend_params, {"rsi_len": 18, "sma_len": 60})

            # Test fallback to default params for a non-existing regime
            unknown_params = manager.get_optimized_parameters("UnknownRegime")
            default_params = {
                'rsi_len': 14,
                'sma_len': 50,
                'bband_len': 20,
                'confluence_n_signals': 2
            }
            self.assertEqual(unknown_params, default_params)

if __name__ == '__main__':
    unittest.main()
