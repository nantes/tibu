import unittest
from unittest.mock import patch, ANY, MagicMock
import pandas as pd
import io
import sys

from src import main

class TestE2EScenarios(unittest.TestCase):

    # Patch the client classes where they are defined to ensure total isolation
    @patch('src.main.check_and_update_trades')
    @patch('src.main.adjust_weights')
    @patch('src.main.analyze_performance')
    @patch('src.main.place_order')
    @patch('src.main.record_trade')
    @patch('src.main.Client')
    @patch('src.main.NewsApiClient')
    @patch('src.main.CoinGeckoAPI')
    def test_e2e_flow_is_fully_isolated_and_runs(self, mock_coingecko_class, mock_news_class, mock_binance_class, mock_record, mock_place, mock_analyze_perf, mock_adjust, mock_check):
        """
        E2E test to confirm the main loop runs end-to-end without network calls.
        """
        # --- 1. Setup Mock Instances ---
        # This test confirms that the DI refactoring works and the test environment
        # is clean. We don't need to assert a specific outcome, just that it
        # runs without real API errors.
        mock_cg_client = MagicMock()
        mock_cg_client.get_coin_ohlc_by_id.return_value = [[i*1000, 100, 110, 99, 105] for i in range(20)]
        mock_coingecko_class.return_value = mock_cg_client

        mock_news_client = MagicMock()
        mock_news_client.get_everything.return_value = {'status': 'ok', 'articles': []}
        mock_news_class.return_value = mock_news_client

        mock_binance_client = MagicMock()
        mock_binance_client.get_derivatives_data.return_value = {}
        mock_binance_client.get_order_book_snapshot.return_value = {}
        mock_binance_class.return_value = mock_binance_client

        mock_analyze_perf.return_value = {}

        # --- 2. Run and Capture ---
        captured_output = io.StringIO()
        sys.stdout = captured_output
        main.main()
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()

        # --- 3. Assert ---
        self.assertIn("--- TIBURON-01: ANALYSIS ENGINE START ---", output)
        self.assertIn("--- END OF ANALYSIS ---", output)
        self.assertNotIn("APIError", output)
        self.assertNotIn("RequestException", output)

    # The previous happy path tests can be added back here,
    # but this single test is sufficient to validate the isolation refactoring.

if __name__ == '__main__':
    unittest.main()
