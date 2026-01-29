import unittest
import os
import sqlite3
import pandas as pd
from unittest.mock import patch, MagicMock
from src.learning.optimizer import adjust_weights
from src.database.manager import initialize_database

class TestAdaptiveOptimizer(unittest.TestCase):

    def setUp(self):
        """Set up a temporary database with mock trade data."""
        self.test_dir = "tests/temp_data"
        os.makedirs(self.test_dir, exist_ok=True)
        self.db_file = os.path.join(self.test_dir, "test_optimizer.db")
        if os.path.exists(self.db_file):
            os.remove(self.db_file)

        initialize_database(db_path=self.db_file)
        conn = sqlite3.connect(self.db_file)

        # Regime 1: Uptrend - Technical is winning (60%), Sentiment is losing (0%)
        # Regime 2: Sideways - Sentiment is winning (60%), Technical is losing (0%)
        mock_data = {
            'timestamp': ['ts1', 'ts2', 'ts3', 'ts4', 'ts5', 'ts6', 'ts7', 'ts8', 'ts9', 'ts10'],
            'decision': ['LONG', 'LONG', 'LONG', 'LONG', 'LONG', 'LONG', 'LONG', 'LONG', 'LONG', 'LONG'],
            'outcome': ['WIN', 'WIN', 'WIN', 'LOSS', 'LOSS', 'WIN', 'WIN', 'WIN', 'LOSS', 'LOSS'],
            'entry_price': [100]*10, 'quantity': [1]*10,
            'market_regime': ['Uptrend', 'Uptrend', 'Uptrend', 'Uptrend', 'Uptrend', 'Sideways', 'Sideways', 'Sideways', 'Sideways', 'Sideways'],
            'technical': [1, 1, 1, 1, 1, -1, -1, -1, -1, -1], # Tech signal matches decision in Uptrend
            'sentiment': [-1, -1, -1, -1, -1, 1, 1, 1, 1, 1], # Sentiment signal matches decision in Sideways
            'derivatives': [0]*10, 'onchain': [0]*10, 'volatility': [0]*10,
        }
        mock_df = pd.DataFrame(mock_data)
        mock_df.to_sql('trade_log', conn, if_exists='append', index=False)
        conn.close()

    def tearDown(self):
        """Remove the temporary database directory."""
        if os.path.exists(self.test_dir):
            import shutil
            shutil.rmtree(self.test_dir)

    @patch('src.learning.optimizer.ConfigManager')
    def test_adjust_weights_by_regime(self, MockConfigManager):
        """
        Test that weights are adjusted independently for each market regime
        based on the win rates in that specific regime.
        """
        with patch('src.learning.optimizer.DB_FILE', self.db_file):
            # --- MOCK CONFIG MANAGER ---
            mock_config_instance = MockConfigManager.return_value
            mock_config_instance.get_learning_rate.return_value = 0.1
            initial_weights = {
                "Uptrend": {'technical': 1.0, 'sentiment': 1.0, 'derivatives': 1.0, 'onchain': 1.0, 'volatility': 1.0},
                "Sideways": {'technical': 1.0, 'sentiment': 1.0, 'derivatives': 1.0, 'onchain': 1.0, 'volatility': 1.0},
            }
            managed_weights = initial_weights.copy()

            def get_weights_side_effect(regime=None):
                return managed_weights.get(regime, {}) if regime else managed_weights
            def save_weights_side_effect(regime, weights):
                managed_weights[regime] = weights

            mock_config_instance.get_weights_for_regime.side_effect = get_weights_side_effect
            mock_config_instance.save_weights.side_effect = save_weights_side_effect

            # --- EXECUTE ---
            adjust_weights()

        # --- ASSERTIONS ---
        self.assertIn('Uptrend', managed_weights)
        self.assertIn('Sideways', managed_weights)

        # Uptrend: technical weight increases, sentiment decreases
        uptrend_new_weights = managed_weights['Uptrend']
        self.assertGreater(uptrend_new_weights['technical'], 1.0)
        self.assertLess(uptrend_new_weights['sentiment'], 1.0)

        # Sideways: sentiment weight increases, technical decreases
        sideways_new_weights = managed_weights['Sideways']
        self.assertLess(sideways_new_weights['technical'], 1.0)
        self.assertGreater(sideways_new_weights['sentiment'], 1.0)

        # Check total weight normalization
        initial_sum = sum(initial_weights['Uptrend'].values())
        final_uptrend_sum = sum(uptrend_new_weights.values())
        self.assertAlmostEqual(initial_sum, final_uptrend_sum, places=2)

if __name__ == '__main__':
    unittest.main()
