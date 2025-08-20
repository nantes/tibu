import unittest
from unittest.mock import patch
import pandas as pd
import numpy as np
import io
import sys

from src import main

class TestE2EHappyPaths(unittest.TestCase):

    @patch('src.main.run_performance_report') # Mock this to avoid file access
    @patch('src.main.record_trade') # Mock this to avoid file access
    @patch('src.main.get_order_book_snapshot')
    @patch('src.main.get_derivatives_data')
    @patch('src.main.get_crypto_news')
    @patch('src.main.get_ohlc_data')
    def test_execute_long_happy_path(self, mock_get_ohlc, mock_get_news, mock_get_derivatives, mock_get_ob, mock_record_trade, mock_run_report):
        """
        E2E test for a scenario where at least 3 layers signal BUY.
        """
        # --- 1. Configure Mocks to create a BUY scenario ---

        # Layer 2 (Technical): Price > SMA -> BUY
        # Provide 20 days of data so SMA can be calculated.
        prices = np.linspace(100, 110, 20) # Prices steadily increasing
        mock_get_ohlc.return_value = pd.DataFrame({'Close': prices})
        # The last price (110) will be > the 20-day SMA (avg of prices).

        # Layer 5 (Sentiment): Extreme Fear -> Contrarian BUY
        mock_get_news.return_value = {
            'articles': ["market is crashing horribly", "this is a total disaster for investors"],
            'totalResults': 2
        }

        # Layer 4 (Derivatives): Crowded shorts -> BUY
        mock_get_derivatives.return_value = {
            'open_interest': pd.DataFrame({'sumOpenInterest': [100, 120]}),
            'funding_rate': pd.DataFrame({'fundingRate': [-0.002, -0.003]})
        }

        # Layer 3 (Microstructure): Large buy wall nearby -> BUY
        # Realistic book with small orders and one big wall.
        # Latest price from OHLC mock is 110. Wall at 108 is within 2%.
        mock_get_ob.return_value = {
            'bids': [['108', '100.0']] + [[f'{108-i}', f'{np.random.rand()*2}'] for i in range(1, 20)],
            'asks': [[f'{112+i}', f'{np.random.rand()*2}'] for i in range(20)]
        }

        # Layer 1 (Narrative) will be NEUTRAL, but we have 4 BUY signals.

        # --- 2. Run the main function and capture output ---
        captured_output = io.StringIO()
        sys.stdout = captured_output
        main.main()
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()

        # --- 3. Assert on the output ---
        self.assertIn("Signal: BUY", output)
        self.assertIn("DECISION: EXECUTE_LONG", output)
        # Check that we got at least 3 BUY signals in the final vector
        buy_count = output.count("'BUY'")
        self.assertGreaterEqual(buy_count, 3)

    @patch('src.main.run_performance_report')
    @patch('src.main.record_trade')
    @patch('src.main.get_order_book_snapshot')
    @patch('src.main.get_derivatives_data')
    @patch('src.main.get_crypto_news')
    @patch('src.main.get_ohlc_data')
    def test_execute_short_happy_path(self, mock_get_ohlc, mock_get_news, mock_get_derivatives, mock_get_ob, mock_record_trade, mock_run_report):
        """
        E2E test for a scenario where at least 3 layers signal SELL.
        """
        # --- Configure Mocks for a SELL scenario ---

        # Layer 2 (Technical): Price < SMA -> SELL
        prices = np.linspace(110, 100, 20) # Prices steadily decreasing
        mock_get_ohlc.return_value = pd.DataFrame({'Close': prices})

        # Layer 5 (Sentiment): Extreme Greed -> Contrarian SELL
        mock_get_news.return_value = {
            'articles': ["market is amazing", "to the moon, incredible rally"],
            'totalResults': 2
        }

        # Layer 4 (Derivatives): Crowded longs -> SELL
        mock_get_derivatives.return_value = {
            'open_interest': pd.DataFrame({'sumOpenInterest': [100, 120]}),
            'funding_rate': pd.DataFrame({'fundingRate': [0.002, 0.003]})
        }

        # Layer 3 (Microstructure): Large sell wall nearby -> SELL
        # Latest price from OHLC mock is 100. Wall at 102 is within 2%.
        mock_get_ob.return_value = {
            'bids': [[f'{98-i}', f'{np.random.rand()*2}'] for i in range(20)],
            'asks': [['102', '100.0']] + [[f'{102+i}', f'{np.random.rand()*2}'] for i in range(1, 20)]
        }

        # --- Run and Assert ---
        captured_output = io.StringIO()
        sys.stdout = captured_output
        main.main()
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()

        self.assertIn("DECISION: EXECUTE_SHORT", output)
        sell_count = output.count("'SELL'")
        self.assertGreaterEqual(sell_count, 3)

if __name__ == '__main__':
    unittest.main()
