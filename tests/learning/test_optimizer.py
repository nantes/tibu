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

        # Generate 20 trades for Uptrend where Technical is King
        # Technical = 1, Sentiment = -1. Decision LONG. Outcome WIN.
        # This means Tech aligns with Win, Sentiment aligns with Loss.
        uptrend_data = {
            'timestamp': [f'u{i}' for i in range(20)],
            'decision': ['LONG'] * 20,
            'outcome': ['WIN'] * 20,
            'entry_price': [100] * 20, 'quantity': [1] * 20,
            'market_regime': ['Uptrend'] * 20,
            'technical': [1] * 20,
            'sentiment': [-1] * 20,
            'derivatives': [0] * 20, 'onchain': [0] * 20, 'volatility': [1] * 20,
            'microstructure': [0] * 20, 'ecosystem': [0] * 20, 'fear_greed': [0] * 20,
            'echo': [0] * 20, 'vision': [0] * 20, 'llm': [0] * 20
        }

        # Generate 20 trades for Sideways where Sentiment is King
        # Technical = 1, Sentiment = -1. Decision SHORT. Outcome WIN.
        # This means Sentiment (-1) matches Decision (SHORT) and Win.
        # Technical (1) opposes Decision.
        sideways_data = {
            'timestamp': [f's{i}' for i in range(20)],
            'decision': ['SHORT'] * 20,
            'outcome': ['WIN'] * 20,
            'entry_price': [100] * 20, 'quantity': [1] * 20,
            'market_regime': ['Sideways'] * 20,
            'technical': [1] * 20,
            'sentiment': [-1] * 20,
            'derivatives': [0] * 20, 'onchain': [0] * 20, 'volatility': [1] * 20,
            'microstructure': [0] * 20, 'ecosystem': [0] * 20, 'fear_greed': [0] * 20,
            'echo': [0] * 20, 'vision': [0] * 20, 'llm': [0] * 20
        }

        mock_df = pd.concat([pd.DataFrame(uptrend_data), pd.DataFrame(sideways_data)], ignore_index=True)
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
        self.assertGreater(uptrend_new_weights['technical'], uptrend_new_weights['sentiment'])

        # Sideways: sentiment weight increases, technical decreases
        sideways_new_weights = managed_weights['Sideways']
        self.assertGreater(sideways_new_weights['sentiment'], sideways_new_weights['technical'])

if __name__ == '__main__':
    unittest.main()
