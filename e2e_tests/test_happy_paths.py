import unittest
from unittest.mock import patch, ANY
import pandas as pd
import numpy as np
import io
import sys

from src import main

class TestE2EHappyPaths(unittest.TestCase):

    @patch('src.main.run_performance_report')
    @patch('src.main.record_trade')
    @patch('src.main.place_order') # New mock for the broker call
    @patch('src.main.get_order_book_snapshot')
    @patch('src.main.get_derivatives_data')
    @patch('src.main.get_crypto_news')
    @patch('src.main.get_ohlc_data')
    def test_execute_long_happy_path(self, mock_get_ohlc, mock_get_news, mock_get_derivatives, mock_get_ob, mock_place_order, mock_record_trade, mock_run_report):
        """ E2E test for a scenario where at least 3 layers signal BUY. """
        # --- Configure Mocks for a BUY scenario ---
        mock_get_ohlc.return_value = pd.DataFrame({'Close': np.linspace(100, 110, 20)})
        mock_get_news.return_value = {'articles': ["market crashing", "disaster"], 'totalResults': 2}
        mock_get_derivatives.return_value = {'open_interest': pd.DataFrame({'sumOpenInterest': [100, 120]}), 'funding_rate': pd.DataFrame({'fundingRate': [-0.002, -0.003]})}
        mock_get_ob.return_value = {'bids': [['108', '100.0']], 'asks': [['112', '1.0']]}

        # --- Run and capture output ---
        captured_output = io.StringIO()
        sys.stdout = captured_output
        main.main()
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()

        # --- Assertions ---
        self.assertIn("DECISION: EXECUTE_LONG", output)
        # Verify that the broker call was made correctly
        mock_place_order.assert_called_once_with(symbol='BTCUSDT', side='BUY', order_type='MARKET', quantity=0.001)
        # Verify that the trade was logged as PENDING
        mock_record_trade.assert_called_once_with(
            'EXECUTE_LONG', 'PENDING', ANY, 0.001, ANY
        )

    @patch('src.main.run_performance_report')
    @patch('src.main.record_trade')
    @patch('src.main.place_order') # New mock for the broker call
    @patch('src.main.get_order_book_snapshot')
    @patch('src.main.get_derivatives_data')
    @patch('src.main.get_crypto_news')
    @patch('src.main.get_ohlc_data')
    def test_execute_short_happy_path(self, mock_get_ohlc, mock_get_news, mock_get_derivatives, mock_get_ob, mock_place_order, mock_record_trade, mock_run_report):
        """ E2E test for a scenario where at least 3 layers signal SELL. """
        # --- Configure Mocks for a SELL scenario ---
        mock_get_ohlc.return_value = pd.DataFrame({'Close': np.linspace(110, 100, 20)})
        mock_get_news.return_value = {'articles': ["to the moon", "amazing rally"], 'totalResults': 2}
        mock_get_derivatives.return_value = {'open_interest': pd.DataFrame({'sumOpenInterest': [100, 120]}), 'funding_rate': pd.DataFrame({'fundingRate': [0.002, 0.003]})}
        mock_get_ob.return_value = {'bids': [['98', '1.0']], 'asks': [['102', '100.0']]}

        # --- Run and Assert ---
        captured_output = io.StringIO()
        sys.stdout = captured_output
        main.main()
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()

        self.assertIn("DECISION: EXECUTE_SHORT", output)
        # Verify that the broker call was made correctly
        mock_place_order.assert_called_once_with(symbol='BTCUSDT', side='SELL', order_type='MARKET', quantity=0.001)
        # Verify that the trade was logged as PENDING
        mock_record_trade.assert_called_once_with(
            'EXECUTE_SHORT', 'PENDING', ANY, 0.001, ANY
        )

if __name__ == '__main__':
    unittest.main()
