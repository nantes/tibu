import unittest
from unittest.mock import patch, ANY
import pandas as pd
import io
import sys

from src import main

class TestE2EScenarios(unittest.TestCase):

    @patch('src.main.check_and_update_trades')
    @patch('src.main.adjust_weights')
    @patch('src.main.analyze_performance')
    @patch('src.main.place_order')
    @patch('src.main.record_trade')
    @patch('src.main.get_all_signals')
    @patch('src.main.get_ohlc_data')
    # This is the critical mock that was missing before
    @patch('src.analysis.load_weights')
    def test_long_happy_path(self, mock_load_weights, mock_get_price, mock_get_signals, mock_record, mock_place, mock_analyze_perf, mock_adjust, mock_check):
        """E2E test for a clear LONG decision path."""
        # --- Setup Mocks ---
        mock_load_weights.return_value = {
            "confluence_threshold": 0.6, # Use a threshold we know will pass
            "weights": {"narrative": 1, "technical": 1, "sentiment": 1, "derivatives": 1, "microstructure": 1}
        }
        mock_get_price.return_value = pd.DataFrame({'Close': [100, 110]})
        mock_get_signals.return_value = {
            'narrative': 1, 'technical': 1, 'sentiment': 1,
            'derivatives': 1, 'microstructure': 1
        }
        mock_analyze_perf.return_value = {}
        mock_place.return_value = {'orderId': 'e2e_order'}

        # --- Run with REAL trading mode ---
        with patch('src.main.is_paper_trading_mode', return_value=False):
            captured_output = io.StringIO()
            sys.stdout = captured_output
            main.main()
            sys.stdout = sys.__stdout__
            output = captured_output.getvalue()

        # --- Assert ---
        self.assertIn("DECISION: LONG", output)
        self.assertTrue(mock_place.called)
        self.assertTrue(mock_record.called)

    @patch('src.main.check_and_update_trades')
    @patch('src.main.adjust_weights')
    @patch('src.main.analyze_performance')
    @patch('src.main.place_order')
    @patch('src.main.record_trade')
    @patch('src.main.get_all_signals')
    @patch('src.main.get_ohlc_data')
    @patch('src.analysis.load_weights')
    def test_paper_trading_mode(self, mock_load_weights, mock_get_price, mock_get_signals, mock_record, mock_place, mock_analyze_perf, mock_adjust, mock_check):
        """E2E test for paper trading mode."""
        mock_load_weights.return_value = {
            "confluence_threshold": 0.6,
            "weights": {"narrative": 1, "technical": 1, "sentiment": 1, "derivatives": 1, "microstructure": 1}
        }
        mock_get_price.return_value = pd.DataFrame({'Close': [100, 110]})
        mock_get_signals.return_value = {'narrative': 1, 'technical': 1, 'sentiment': 1, 'derivatives': 1, 'microstructure': 1}
        mock_analyze_perf.return_value = {}

        with patch('src.main.is_paper_trading_mode', return_value=True):
            captured_output = io.StringIO()
            sys.stdout = captured_output
            main.main()
            sys.stdout = sys.__stdout__
            output = captured_output.getvalue()

        self.assertIn("DECISION: LONG", output)
        self.assertFalse(mock_place.called) # Should not place real order
        self.assertTrue(mock_record.called)  # Should still log the trade

if __name__ == '__main__':
    unittest.main()
