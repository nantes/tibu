import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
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
            "target_slug": "bitcoin",
            "paper_trading_mode": False,
            "cycle_interval_seconds": 60,
            "weights": {
                "technical": 1.0, "sentiment": 1.0,
                "derivatives": 1.0, "onchain": 1.0
            }
        }

        # Mock data designed to produce BUY signals from each layer
        self.mock_santiment_data = {
            "ohlcv": [{'close': 50000}], # Provide a price for the execution module
            "open_interest": [{'value': 900, 'datetime': '2025-09-29'}, {'value': 1000, 'datetime': '2025-09-30'}],
            "funding_rate": [{'value': -0.1, 'datetime': '2025-09-30'}],
            "sentiment_balance": [{'value': -0.6, 'datetime': '2025-09-30'}],
            "exchange_inflow": [{'datetime': f'2025-08-{10+i}', 'value': i%5} for i in range(15)],
            "exchange_outflow": [{'datetime': f'2025-08-{10+i}', 'value': i%2} for i in range(14)] + [{'datetime': '2025-08-24', 'value': 10000}]
        }

        self.patchers = {
            'os_getenv': patch('src.data_fetcher.os.getenv'),
            'ConfigManager': patch('src.main.ConfigManager'),
            'get_all_metrics': patch('src.main.get_all_metrics'),
            'get_technical_signal': patch('src.main.AnalysisEngine.get_technical_signal'), # Mocking the method directly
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
        self.mocks['os_getenv'].return_value = 'dummy_santiment_key'

        mock_cm_instance = self.mocks['ConfigManager'].return_value
        mock_cm_instance.get_target_slug.return_value = self.mock_config['target_slug']
        mock_cm_instance.get_cycle_interval.return_value = self.mock_config['cycle_interval_seconds']
        mock_cm_instance.get_weights.return_value = self.mock_config['weights']

        self.mocks['get_all_metrics'].return_value = self.mock_santiment_data
        # Force the technical signal to be a BUY
        self.mocks['get_technical_signal'].return_value = 1

    def test_e2e_long_decision(self):
        """E2E Test: A clear LONG signal should result in a trade."""
        self.start_mocks()
        self.configure_mocks_for_long_signal()
        self.mocks['ConfigManager'].return_value.is_paper_trading_mode.return_value = False

        with self.assertRaises(StopTestLoop):
            main.main()

        self.mocks['place_order'].assert_called_once()
        self.mocks['record_trade'].assert_called_once()

    def test_e2e_paper_trading_mode(self):
        """E2E Test: A clear LONG signal in paper trading mode should NOT place a real trade."""
        self.start_mocks()
        self.configure_mocks_for_long_signal()
        self.mocks['ConfigManager'].return_value.is_paper_trading_mode.return_value = True

        with self.assertRaises(StopTestLoop):
            main.main()

        self.mocks['place_order'].assert_not_called()
        self.mocks['record_trade'].assert_called_once()

if __name__ == '__main__':
    unittest.main()
