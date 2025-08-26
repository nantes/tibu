import unittest
import os
import sqlite3
import pandas as pd
from unittest.mock import patch, MagicMock
from src.learning.optimizer import adjust_weights, ANALYTICAL_LAYERS, MIN_TRADES_FOR_ADJUSTMENT

class TestSystemIntegrity(unittest.TestCase):

    def setUp(self):
        """Set up a temporary database for testing."""
        self.db_file = "test_integrity.db"
        if os.path.exists(self.db_file):
            os.remove(self.db_file)
        self.conn = sqlite3.connect(self.db_file)

        # Create a base DataFrame that represents a "good" trade log
        num_trades = MIN_TRADES_FOR_ADJUSTMENT
        self.base_trade_data = {
            'timestamp': [f'2023-01-01T12:0{i}:00Z' for i in range(num_trades)],
            'decision': ['LONG'] * num_trades,
            'outcome': ['WIN'] * num_trades,
            'entry_price': [100] * num_trades,
            'quantity': [1] * num_trades,
        }
        for layer in ANALYTICAL_LAYERS:
            self.base_trade_data[layer] = [1] * num_trades

    def tearDown(self):
        """Close the connection and remove the temporary database."""
        self.conn.close()
        if os.path.exists(self.db_file):
            os.remove(self.db_file)

    @patch('src.learning.optimizer.DB_FILE', "test_integrity.db")
    @patch('src.learning.optimizer.ConfigManager')
    def test_adjust_weights_handles_missing_regime_column(self, MockConfigManager):
        """
        Test that adjust_weights runs without error if 'market_regime' column is missing.
        This simulates an old version of the trade log.
        """
        # --- Setup Mocks ---
        mock_config_instance = MockConfigManager.return_value
        mock_config_instance.get_learning_rate.return_value = 0.05
        mock_config_instance.get_weights.return_value = {layer: 1.0 for layer in ANALYTICAL_LAYERS}

        # Create a DataFrame *without* the 'market_regime' column and save to DB
        bad_trade_data = self.base_trade_data.copy()
        mock_df = pd.DataFrame(bad_trade_data)
        # Here we create a table that specifically lacks the 'market_regime' column
        mock_df.to_sql('trade_log', self.conn, if_exists='replace', index=False)

        # --- Execute and Assert ---
        # The test will pass if this function call completes without raising an exception.
        try:
            adjust_weights()
        except Exception as e:
            self.fail(f"adjust_weights failed with an unexpected exception, indicating it did not handle the missing 'market_regime' column gracefully. Error: {e}")

if __name__ == '__main__':
    unittest.main()
