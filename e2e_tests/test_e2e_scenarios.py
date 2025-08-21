import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import pandas_ta as ta
import io
import sys
import numpy as np

class StopTestLoop(Exception):
    pass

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
                "derivatives": 1.0, "microstructure": 1.0, "onchain": 1.0
            }
        }

        # --- Mock Data Payloads (designed to produce BUY signals) ---
        self.mock_ohlc_df = pd.DataFrame({'Close': np.linspace(100, 150, 60)})
        self.mock_derivatives_data = {
            'last_trade_price': 95, 'open_price_today': 100,
            'latest_open_interest': 1000, 'previous_open_interest': 900
        }
        self.mock_microstructure_data = {'a': ['125.1'], 'b': ['125.0'], 'c': ['125.05']}
        # On-chain: Add variance to historical data to avoid std_dev = 0
        self.mock_onchain_data = [{'v': i % 3} for i in range(14)] + [{'v': -10000}]

        self.patchers = {
            'os_getenv': patch('src.main.os.getenv'),
            'ConfigManager': patch('src.main.ConfigManager'),
            'NewsApiClient': patch('src.main.NewsApiClient'),
            'ta': patch('pandas.core.frame.DataFrame.ta'), # Patch pandas_ta
            'get_ohlc_data': patch('src.main.get_ohlc_data'),
            'get_derivatives_data': patch('src.main.get_derivatives_data'),
            'get_ticker_data': patch('src.main.get_ticker_data'),
            'get_exchange_netflow_data': patch('src.main.get_exchange_netflow_data'),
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
        self.mocks['os_getenv'].return_value = 'dummy_news_api_key'

        mock_cm_instance = self.mocks['ConfigManager'].return_value
        mock_cm_instance.get_target_pair.return_value = self.mock_config['target_pair']
        mock_cm_instance.get_cycle_interval.return_value = self.mock_config['cycle_interval_seconds']
        mock_cm_instance.get_weights.return_value = self.mock_config['weights']

        mock_news_instance = self.mocks['NewsApiClient'].return_value
        def get_everything_side_effect(*args, **kwargs):
            query = kwargs.get('q')
            if query == 'AI': return {'status': 'ok', 'totalResults': 200, 'articles': []}
            elif query == 'cryptocurrency': return {'status': 'ok', 'totalResults': 10, 'articles': [{'title': 'terrible crashing disaster'}]}
            else: return {'status': 'ok', 'totalResults': 10, 'articles': []}
        mock_news_instance.get_everything.side_effect = get_everything_side_effect

        # Configure the pandas_ta mock
        self.mocks['ta'].sma.return_value = None
        self.mocks['ta'].rsi.return_value = None
        self.mocks['ta'].bbands.return_value = None

        # Manually add indicator columns and set values for a BUY signal
        self.mock_ohlc_df['SMA_50'] = 100
        self.mock_ohlc_df['RSI_14'] = 29 # BUY
        self.mock_ohlc_df['BBL_20_2.0'] = 98
        self.mock_ohlc_df['BBU_20_2.0'] = 102
        # Set a close price that creates a second BUY signal
        self.mock_ohlc_df.iloc[-1, self.mock_ohlc_df.columns.get_loc('Close')] = 101 # BUY

        self.mocks['get_ohlc_data'].return_value = self.mock_ohlc_df
        self.mocks['get_derivatives_data'].return_value = self.mock_derivatives_data
        self.mocks['get_ticker_data'].return_value = self.mock_microstructure_data
        self.mocks['get_exchange_netflow_data'].return_value = self.mock_onchain_data

    def test_e2e_long_decision_real_trading(self):
        self.start_mocks()
        self.configure_mocks_for_long_signal()
        self.mocks['ConfigManager'].return_value.is_paper_trading_mode.return_value = False

        captured_output = io.StringIO()
        sys.stdout = captured_output
        with self.assertRaises(StopTestLoop):
            main.main()
        sys.stdout = sys.__stdout__

        self.assertIn("FINAL DECISION: LONG", captured_output.getvalue())
        self.mocks['place_order'].assert_called_once()
        self.mocks['record_trade'].assert_called_once()

    def test_e2e_paper_trading_mode(self):
        self.start_mocks()
        self.configure_mocks_for_long_signal()
        self.mocks['ConfigManager'].return_value.is_paper_trading_mode.return_value = True

        with self.assertRaises(StopTestLoop):
            main.main()

        self.mocks['place_order'].assert_not_called()
        self.mocks['record_trade'].assert_called_once()

if __name__ == '__main__':
    unittest.main()
