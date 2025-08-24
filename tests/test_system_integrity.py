import unittest
import pandas as pd
from unittest.mock import patch, MagicMock
from src.learning.optimizer import adjust_weights, ANALYTICAL_LAYERS, MIN_TRADES_FOR_ADJUSTMENT

class TestSystemIntegrity(unittest.TestCase):

    def setUp(self):
        """Set up common data for tests."""
        # Create a base DataFrame that represents a "good" trade log
        # We need enough trades to pass the MIN_TRADES_FOR_ADJUSTMENT check
        num_trades = MIN_TRADES_FOR_ADJUSTMENT
        self.base_trade_data = {
            'timestamp': [f'2023-01-01T12:0{i}:00Z' for i in range(num_trades)],
            'decision': ['LONG'] * num_trades,
            'outcome': ['WIN'] * num_trades,
            'entry_price': [100] * num_trades,
            'quantity': [1] * num_trades,
            'market_regime': ['Uptrend'] * num_trades
        }
        # Add columns for each analytical layer
        for layer in ANALYTICAL_LAYERS:
            self.base_trade_data[layer] = [1] * num_trades # Assume all signals were LONG

    @patch('src.learning.optimizer.ConfigManager')
    @patch('pandas.read_csv')
    def test_adjust_weights_handles_missing_regime_column(self, mock_read_csv, MockConfigManager):
        """
        Test that adjust_weights runs without error if 'market_regime' column is missing.
        This simulates an old version of the trade log.
        """
        # --- Setup Mocks ---
        # Mock ConfigManager to return default values
        mock_config_instance = MockConfigManager.return_value
        mock_config_instance.get_learning_rate.return_value = 0.05
        mock_config_instance.get_weights.return_value = {layer: 1.0 for layer in ANALYTICAL_LAYERS}

        # Create a DataFrame *without* the 'market_regime' column
        bad_trade_data = self.base_trade_data.copy()
        del bad_trade_data['market_regime']
        mock_df = pd.DataFrame(bad_trade_data)

        # Make pandas.read_csv return our corrupted DataFrame
        mock_read_csv.return_value = mock_df

        # --- Execute and Assert ---
        # The test will pass if this function call completes without raising an exception.
        # If the bug were present, this would raise a KeyError.
        try:
            adjust_weights()
        except KeyError as e:
            self.fail(f"adjust_weights failed with a KeyError, indicating it did not handle the missing 'market_regime' column gracefully. Error: {e}")

if __name__ == '__main__':
    unittest.main()
