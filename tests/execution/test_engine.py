import unittest
import pandas as pd
from unittest.mock import patch
from src.execution.engine import make_decision, simulate_trade_outcome

class TestExecutionEngine(unittest.TestCase):

    def test_simulate_trade_outcome(self):
        """Test the trade outcome simulation logic (unchanged)."""
        price_up_df = pd.DataFrame({'Close': [100, 110]})
        self.assertEqual(simulate_trade_outcome('EXECUTE_LONG', price_up_df), 'WIN')
        price_down_df = pd.DataFrame({'Close': [110, 100]})
        self.assertEqual(simulate_trade_outcome('EXECUTE_SHORT', price_down_df), 'WIN')

    @patch('src.execution.engine.load_weights')
    def test_make_decision_weighted_long(self, mock_load_weights):
        """Test weighted decision logic for EXECUTE_LONG."""
        # Mock the weights dictionary
        mock_load_weights.return_value = {
            "signal_narrative": 1.0, "signal_technical": 1.5, "signal_sentiment": 1.0,
            "signal_derivatives": 1.0, "signal_microstructure": 0.5
        }

        # Scenario 1: 3 standard signals -> score = 1.0 + 1.0 + 1.0 = 3.0 >= 2.5 -> LONG
        signals1 = ['BUY', 'NEUTRAL', 'BUY', 'BUY', 'NEUTRAL']
        self.assertEqual(make_decision(signals1), 'EXECUTE_LONG')

        # Scenario 2: 2 strong signals -> score = 1.5 (tech) + 1.0 (deriv) = 2.5 >= 2.5 -> LONG
        signals2 = ['NEUTRAL', 'BUY', 'NEUTRAL', 'BUY', 'NEUTRAL']
        self.assertEqual(make_decision(signals2), 'EXECUTE_LONG')

    @patch('src.execution.engine.load_weights')
    def test_make_decision_weighted_short(self, mock_load_weights):
        """Test weighted decision logic for EXECUTE_SHORT."""
        mock_load_weights.return_value = {
            "signal_narrative": 1.0, "signal_technical": 1.5, "signal_sentiment": 1.0,
            "signal_derivatives": 1.0, "signal_microstructure": 0.5
        }

        # Scenario: 3 standard signals -> score = -1.0 -1.0 -1.0 = -3.0 <= -2.5 -> SHORT
        signals = ['SELL', 'NEUTRAL', 'SELL', 'SELL', 'NEUTRAL']
        self.assertEqual(make_decision(signals), 'EXECUTE_SHORT')

    @patch('src.execution.engine.load_weights')
    def test_make_decision_weighted_hold(self, mock_load_weights):
        """Test weighted decision logic for HOLD."""
        mock_load_weights.return_value = {
            "signal_narrative": 1.0, "signal_technical": 1.5, "signal_sentiment": 1.0,
            "signal_derivatives": 1.0, "signal_microstructure": 0.5
        }

        # Scenario: Mixed signals, score is not high enough -> score = 1.5 - 1.0 = 0.5 -> HOLD
        signals = ['NEUTRAL', 'BUY', 'SELL', 'NEUTRAL', 'NEUTRAL']
        self.assertEqual(make_decision(signals), 'HOLD')

if __name__ == '__main__':
    unittest.main()
