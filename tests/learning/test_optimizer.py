import unittest
from unittest.mock import patch, MagicMock
from src.learning.optimizer import adjust_weights
from src.config.manager import ConfigManager

class TestLearningOptimizer(unittest.TestCase):

    def setUp(self):
        """Set up a mock ConfigManager for the tests."""
        self.mock_config_manager = MagicMock(spec=ConfigManager)

    @patch('src.learning.optimizer.analyze_performance')
    def test_adjust_weights_incremental_and_normalized(self, mock_analyze):
        """Test that weights are adjusted correctly based on performance."""

        mock_analyze.return_value = {
            'win_rate_by_layer': {
                'technical': {'win_rate': 60.0, 'trades': 10}, # Should increase
                'sentiment': {'win_rate': 40.0, 'trades': 10}, # Should decrease
            }
        }

        # Configure the mock ConfigManager
        self.mock_config_manager.get_learning_rate.return_value = 0.1
        self.mock_config_manager.get_weights.return_value = {'technical': 1.0, 'sentiment': 1.0}

        # Call the function with the mock manager
        adjust_weights(self.mock_config_manager)

        # Assert that save_weights was called
        self.mock_config_manager.save_weights.assert_called_once()

        # Get the new weights that were passed to save_weights
        saved_weights = self.mock_config_manager.save_weights.call_args[0][0]

        # Expected: tech=1.1, sent=0.9. Total=2.0. Normalized total should also be 2.0.
        self.assertAlmostEqual(saved_weights['technical'], 1.1)
        self.assertAlmostEqual(saved_weights['sentiment'], 0.9)

    @patch('src.learning.optimizer.analyze_performance')
    def test_no_adjustment_if_not_enough_trades(self, mock_analyze):
        """Test that weights are not adjusted if there are not enough trades."""
        mock_analyze.return_value = {
            'win_rate_by_layer': {
                'technical': {'win_rate': 80.0, 'trades': 4} # Only 4 trades
            }
        }

        self.mock_config_manager.get_learning_rate.return_value = 0.1
        self.mock_config_manager.get_weights.return_value = {'technical': 1.0}

        adjust_weights(self.mock_config_manager)

        # save_weights should not have been called
        self.mock_config_manager.save_weights.assert_not_called()

if __name__ == '__main__':
    unittest.main()
