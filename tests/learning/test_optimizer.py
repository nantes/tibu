import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
from src.learning.optimizer import adjust_weights

class TestAdaptiveOptimizer(unittest.TestCase):

    @patch('src.learning.optimizer.pd.read_csv')
    @patch('src.learning.optimizer.ConfigManager')
    def test_adjust_weights_by_regime(self, MockConfigManager, mock_read_csv):
        """
        Test that weights are adjusted independently for each market regime
        based on the win rates in that specific regime.
        """
        # --- MOCK DATA ---
        # Regime 1: Uptrend - Technical is winning (60%), Sentiment is losing (0%)
        # Regime 2: Sideways - Sentiment is winning (60%), Technical is losing (0%)
        mock_data = {
            'timestamp': ['ts1', 'ts2', 'ts3', 'ts4', 'ts5', 'ts6', 'ts7', 'ts8', 'ts9', 'ts10'],
            'decision': ['LONG', 'LONG', 'LONG', 'LONG', 'LONG', 'LONG', 'LONG', 'LONG', 'LONG', 'LONG'],
            'outcome': ['WIN', 'WIN', 'WIN', 'LOSS', 'LOSS', 'WIN', 'WIN', 'WIN', 'LOSS', 'LOSS'],
            'entry_price': [100]*10,
            'quantity': [1]*10,
            'market_regime': ['Uptrend', 'Uptrend', 'Uptrend', 'Uptrend', 'Uptrend', 'Sideways', 'Sideways', 'Sideways', 'Sideways', 'Sideways'],
            'technical': ['LONG', 'LONG', 'LONG', 'LONG', 'LONG', 'SHORT', 'SHORT', 'SHORT', 'SHORT', 'SHORT'],
            'sentiment': ['SHORT', 'SHORT', 'SHORT', 'SHORT', 'SHORT', 'LONG', 'LONG', 'LONG', 'LONG', 'LONG'],
            'derivatives': ['NEUTRAL']*10,
            'onchain': ['NEUTRAL']*10,
            'volatility': ['NEUTRAL']*10,
        }
        mock_df = pd.DataFrame(mock_data)
        mock_read_csv.return_value = mock_df

        # --- MOCK CONFIG MANAGER ---
        mock_config_instance = MockConfigManager.return_value
        mock_config_instance.get_learning_rate.return_value = 0.1

        initial_weights = {
            "Uptrend": {'technical': 1.0, 'sentiment': 1.0, 'derivatives': 1.0, 'onchain': 1.0, 'volatility': 1.0},
            "Sideways": {'technical': 1.0, 'sentiment': 1.0, 'derivatives': 1.0, 'onchain': 1.0, 'volatility': 1.0},
        }

        # This is a bit tricky. When get_weights is called, we need to return the specific regime's weights.
        # When save_weights is called, we need to capture the new weights to check them later.
        # The new weights will be used in the next call to get_weights.

        # Let's use a dictionary to store the weights that the mock config manager "manages"
        managed_weights = initial_weights.copy()

        def get_weights_side_effect(regime=None):
            if regime:
                return managed_weights.get(regime, {})
            return managed_weights

        def save_weights_side_effect(regime, weights):
            managed_weights[regime] = weights

        mock_config_instance.get_weights.side_effect = get_weights_side_effect
        mock_config_instance.save_weights.side_effect = save_weights_side_effect

        # --- EXECUTE ---
        adjust_weights()

        # --- ASSERTIONS ---
        # Check that save_weights was called for both regimes
        # The side_effect already updated our 'managed_weights' dictionary
        self.assertIn('Uptrend', managed_weights)
        self.assertIn('Sideways', managed_weights)

        # Uptrend assertions: technical weight should increase, sentiment should decrease
        uptrend_new_weights = managed_weights['Uptrend']
        self.assertGreater(uptrend_new_weights['technical'], 1.0)
        self.assertLess(uptrend_new_weights['sentiment'], 1.0)

        # Sideways assertions: sentiment weight should increase, technical should decrease
        sideways_new_weights = managed_weights['Sideways']
        self.assertLess(sideways_new_weights['technical'], 1.0)
        self.assertGreater(sideways_new_weights['sentiment'], 1.0)

        # Check total weight normalization (sum of weights should be approx the same)
        initial_uptrend_sum = sum(initial_weights['Uptrend'].values())
        final_uptrend_sum = sum(uptrend_new_weights.values())
        self.assertAlmostEqual(initial_uptrend_sum, final_uptrend_sum, places=2)

        initial_sideways_sum = sum(initial_weights['Sideways'].values())
        final_sideways_sum = sum(sideways_new_weights.values())
        self.assertAlmostEqual(initial_sideways_sum, final_sideways_sum, places=2)

if __name__ == '__main__':
    unittest.main()
