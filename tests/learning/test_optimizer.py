import unittest
from unittest.mock import patch
from src.learning import optimizer

class TestLearningOptimizer(unittest.TestCase):

    @patch('src.learning.optimizer.save_weights')
    @patch('src.learning.optimizer.load_weights')
    @patch('src.learning.optimizer.analyze_performance')
    def test_adjust_weights(self, mock_analyze, mock_load, mock_save):
        """Test that weights are adjusted correctly based on performance."""

        # 1. Setup Mocks
        # Mock the performance report
        mock_analyze.return_value = {
            'win_rate_by_layer': {
                'signal_technical': {'win_rate': 60.0, 'trades': 10}, # Should increase weight
                'signal_sentiment': {'win_rate': 40.0, 'trades': 10}, # Should decrease weight
                'signal_narrative': {'win_rate': 50.0, 'trades': 10}, # Should not change
                'signal_derivatives': {'win_rate': 70.0, 'trades': 4},  # Should not change (not enough trades)
            }
        }

        # Mock the current weights
        initial_weights = {
            'signal_technical': 1.0, 'signal_sentiment': 1.0,
            'signal_narrative': 1.0, 'signal_derivatives': 1.0
        }
        mock_load.return_value = initial_weights

        # 2. Call the function
        optimizer.adjust_weights()

        # 3. Assertions
        # Check that the save function was called
        self.assertTrue(mock_save.called)

        # Get the new weights that were passed to save_weights
        saved_weights = mock_save.call_args[0][0]

        # Assert weights were adjusted correctly
        self.assertAlmostEqual(saved_weights['signal_technical'], 1.1) # Increased
        self.assertAlmostEqual(saved_weights['signal_sentiment'], 0.9) # Decreased
        self.assertAlmostEqual(saved_weights['signal_narrative'], 1.0) # Unchanged
        self.assertAlmostEqual(saved_weights['signal_derivatives'], 1.0) # Unchanged

    @patch('src.learning.optimizer.save_weights')
    @patch('src.learning.optimizer.load_weights')
    @patch('src.learning.optimizer.analyze_performance')
    def test_adjust_weights_respects_max_min_caps(self, mock_analyze, mock_load, mock_save):
        """Test that weight adjustments respect the defined MAX and MIN caps."""
        mock_analyze.return_value = {'win_rate_by_layer': {
            'signal_technical': {'win_rate': 80.0, 'trades': 10}, # High win rate
            'signal_sentiment': {'win_rate': 20.0, 'trades': 10}, # Low win rate
        }}
        # Set weights to be near the caps
        initial_weights = {'signal_technical': 1.95, 'signal_sentiment': 0.55}
        mock_load.return_value = initial_weights

        optimizer.adjust_weights()

        saved_weights = mock_save.call_args[0][0]

        # Should be capped at MAX_WEIGHT (2.0)
        self.assertAlmostEqual(saved_weights['signal_technical'], optimizer.MAX_WEIGHT)
        # Should be capped at MIN_WEIGHT (0.5)
        self.assertAlmostEqual(saved_weights['signal_sentiment'], optimizer.MIN_WEIGHT)

if __name__ == '__main__':
    unittest.main()
