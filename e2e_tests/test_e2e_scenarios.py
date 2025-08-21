import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import io
import sys

# Since main() is now in a loop, we need a way to break it for testing.
class StopTestLoop(Exception):
    pass

# We import main and then can patch its dependencies.
from src import main

class TestE2EScenarios(unittest.TestCase):

    def setUp(self):
        """Prepare all necessary mocks for the E2E tests."""

        self.mock_config = {
            "target_pair": "XBTUSD",
            "paper_trading_mode": False,
            "cycle_interval_seconds": 60,
            "weights": {
                "narrative": 1.0, "technical": 1.0, "sentiment": 1.0,
                "derivatives": 1.0, "microstructure": 1.0
            }
        }

        # Create a DataFrame with 25 periods of rising prices to satisfy SMA(20)
        ohlc_data = {'Close': [100 + i for i in range(25)]}
        self.mock_ohlc_df = pd.DataFrame(ohlc_data)
        self.mock_derivatives_data = {'volume_24h': 2000.0}
        self.mock_microstructure_data = {'a': ['125.1'], 'b': ['125.0'], 'c': ['125.05']}
        self.mock_news_headlines = {'articles': ['good news everyone'], 'totalResults': 1}

        self.patchers = {
            'os_getenv': patch('src.main.os.getenv'),
            'ConfigManager': patch('src.main.ConfigManager'),
            'NewsApiClient': patch('src.main.NewsApiClient'),
            'get_ohlc_data': patch('src.main.get_ohlc_data'),
            'get_derivatives_data': patch('src.main.get_derivatives_data'),
            'get_ticker_data': patch('src.main.get_ticker_data'),
            'place_order': patch('src.main.place_order'),
            'record_trade': patch('src.main.record_trade'),
            'check_and_update_trades': patch('src.main.check_and_update_trades'),
            'analyze_performance': patch('src.main.analyze_performance'),
            'adjust_weights': patch('src.main.adjust_weights'),
            'time_sleep': patch('src.main.time.sleep', side_effect=StopTestLoop)
        }

        self.mocks = {}

    def start_mocks(self):
        for name, patcher in self.patchers.items():
            self.mocks[name] = patcher.start()
            self.addCleanup(patcher.stop)

    def configure_mocks_for_long_signal(self):
        """Helper to configure all mocks to produce a clear LONG signal."""
        # --- Configure os.getenv ---
        # This ensures the NewsApiClient is instantiated in main
        self.mocks['os_getenv'].return_value = 'dummy_news_api_key'

        # --- Configure ConfigManager ---
        mock_cm_instance = self.mocks['ConfigManager'].return_value
        mock_cm_instance.get_target_pair.return_value = self.mock_config['target_pair']
        mock_cm_instance.get_cycle_interval.return_value = self.mock_config['cycle_interval_seconds']
        mock_cm_instance.get_weights.return_value = self.mock_config['weights']
        # The paper trading mode is set per-test

        # --- Configure NewsApiClient ---
        mock_news_instance = self.mocks['NewsApiClient'].return_value

        def get_everything_side_effect(*args, **kwargs):
            query = kwargs.get('q')
            if query == 'AI':
                # Dominant narrative
                return {'status': 'ok', 'totalResults': 200, 'articles': []}
            elif query == 'cryptocurrency':
                # Negative headline for contrarian sentiment BUY signal
                return {'status': 'ok', 'totalResults': 10, 'articles': [{'title': 'Crypto is terrible crashing disaster bearish'}]}
            else:
                # Other narratives
                return {'status': 'ok', 'totalResults': 10, 'articles': []}

        mock_news_instance.get_everything.side_effect = get_everything_side_effect

        # --- Configure Data Fetchers ---
        # All data will be positive to generate a clear signal
        self.mocks['get_ohlc_data'].return_value = self.mock_ohlc_df
        self.mocks['get_derivatives_data'].return_value = self.mock_derivatives_data
        self.mocks['get_ticker_data'].return_value = self.mock_microstructure_data

        # --- Configure Analyzers (by controlling their data) ---
        # We don't need to mock the analyzers themselves, just their input data.
        # The mock data is set up to generate:
        # Technical: 1 (price > sma)
        # Derivatives: 0 (neutral by design)
        # Microstructure: 1 (tight spread)
        # Sentiment: 1 (positive sentiment)
        # Narrative: 1 (positive narrative)
        # This will result in a strong positive score.

    def test_e2e_long_decision_real_trading(self):
        """E2E Test: A clear LONG signal should result in a real trade being placed."""
        self.start_mocks()
        self.configure_mocks_for_long_signal()

        # Set paper trading mode to FALSE for this test
        self.mocks['ConfigManager'].return_value.is_paper_trading_mode.return_value = False

        captured_output = io.StringIO()
        sys.stdout = captured_output
        with self.assertRaises(StopTestLoop):
            main.main()
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()

        self.assertIn("FINAL DECISION: LONG", output)
        self.mocks['place_order'].assert_called_once()
        self.mocks['record_trade'].assert_called_once()
        self.mocks['time_sleep'].assert_called_once_with(self.mock_config['cycle_interval_seconds'])

    def test_e2e_paper_trading_mode(self):
        """E2E Test: A clear LONG signal in paper trading mode should NOT place a real trade."""
        self.start_mocks()
        self.configure_mocks_for_long_signal()

        # Set paper trading mode to TRUE for this test
        self.mocks['ConfigManager'].return_value.is_paper_trading_mode.return_value = True

        with self.assertRaises(StopTestLoop):
            main.main()

        self.mocks['place_order'].assert_not_called()
        self.mocks['record_trade'].assert_called_once()

if __name__ == '__main__':
    unittest.main()
