import unittest
from unittest.mock import patch, MagicMock
from src.learning import optimizer

class TestLearningOptimizer(unittest.TestCase):

    @patch('src.learning.optimizer.save_weights')
    @patch('src.learning.optimizer.load_weights')
    @patch('src.learning.optimizer.analyze_performance')
    def test_adjust_weights_incremental_and_normalized(self, mock_analyze, mock_load, mock_save):
        """Test that weights are adjusted incrementally and then normalized."""

        mock_analyze.return_value = {
            'win_rate_by_layer': {
                'technical': {'win_rate': 60.0, 'trades': 10}, # Increase
                'sentiment': {'win_rate': 40.0, 'trades': 10}, # Decrease
            }
        }

        initial_config = {
            'learning_rate': 0.1,
            'weights': {'technical': 1.0, 'sentiment': 1.0}
        }
        mock_load.return_value = initial_config

        optimizer.adjust_weights()

        self.assertTrue(mock_save.called)
        saved_config = mock_save.call_args[0][0]
        saved_weights = saved_config['weights']

        # Expected: tech=1.1, sent=0.9. Total=2.0. Normalized total should also be 2.0.
        self.assertAlmostEqual(saved_weights['technical'], 1.1)
        self.assertAlmostEqual(saved_weights['sentiment'], 0.9)

    @patch('src.learning.optimizer.save_weights')
    def test_no_adjustment_if_not_enough_trades(self, mock_save):
        """Test that weights are not adjusted if there are not enough trades."""
        with patch('src.learning.optimizer.load_weights') as mock_load:
            with patch('src.learning.optimizer.analyze_performance') as mock_analyze:
                mock_load.return_value = {'learning_rate': 0.1, 'weights': {'technical': 1.0}}
                mock_analyze.return_value = {'win_rate_by_layer': {
                    'technical': {'win_rate': 80.0, 'trades': 4}
                }}

                optimizer.adjust_weights()

                self.assertFalse(mock_save.called)

if __name__ == '__main__':
    unittest.main()
