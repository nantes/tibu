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
            # Price down, OI up, funding negative -> BUY
            "ohlcv": [{'datetime': '2025-08-24T00:00:00Z', 'open': 52000, 'close': 51000, 'high': 52000, 'low': 51000},
                      {'datetime': '2025-08-24T01:00:00Z', 'open': 51000, 'close': 50000, 'high': 51000, 'low': 50000}],
            "open_interest": [{'datetime': '2025-08-24T00:00:00Z', 'value': 900}, {'datetime': '2025-08-24T01:00:00Z', 'value': 1000}],
            "funding_rate": [{'datetime': '2025-08-24T00:00:00Z', 'value': -0.1}],
            # Extreme fear -> BUY
            "sentiment_balance": [{'datetime': '2025-08-24T00:00:00Z', 'value': -0.9}],
            # Extreme outflow -> BUY
            "exchange_inflow": [{'datetime': f'2025-08-{10+i}T00:00:00Z', 'value': 100} for i in range(15)],
            "exchange_outflow": [{'datetime': f'2025-08-{10+i}T00:00:00Z', 'value': 100} for i in range(14)] + [{'datetime': '2025-08-24T00:00:00Z', 'value': 10000}]
        }

        self.patchers = {
            'os_getenv': patch('src.data_fetcher.os.getenv'),
            'ConfigManager': patch('src.main.ConfigManager'),
            'MexcBroker': patch('src.main.MexcBroker'),
            'TwitterFetcher': patch('src.main.TwitterFetcher'),
            'get_all_metrics': patch('src.main.get_all_metrics'),
            'fetch_asset_news': patch('src.main.fetch_asset_news'),
            'get_technical_signal': patch('src.main.AnalysisEngine.get_technical_signal'), # Mocking the method directly
            'record_trade': patch('src.main.record_trade'),
            'check_and_update_trades': patch('src.main.check_and_update_trades'),
            'analyze_performance': patch('src.main.analyze_performance'),
            'adjust_weights': patch('src.main.adjust_weights'),
            'time_sleep': patch('src.main.time.sleep', side_effect=StopTestLoop),
            'detect_market_regime': patch('src.main.detect_market_regime'),
            'get_latest_ohlcv': patch('src.main.get_latest_ohlcv'),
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
        mock_cm_instance.get_full_cycle_interval.return_value = self.mock_config['cycle_interval_seconds']
        mock_cm_instance.is_light_cycle_enabled.return_value = False  # Force full cycle for tests
        mock_cm_instance.get_weights_for_regime.return_value = self.mock_config['weights']
        # Configure the new specific getters for volatility thresholds
        mock_cm_instance.get_volatility_min_threshold.return_value = -1.0
        mock_cm_instance.get_volatility_max_threshold.return_value = 1.0
        mock_cm_instance.get_stop_loss_pct.return_value = 0.02
        mock_cm_instance.get_take_profit_pct.return_value = 0.04
        mock_cm_instance.get_risk_pct.return_value = 0.01 # Risk 1%
        mock_cm_instance.get_echo_similarity_threshold.return_value = 0.8
        mock_cm_instance.get_strategy_config.return_value = {'name': 'ConfluenceStrategy', 'params': {'confluence_threshold': 0.7}}
        mock_cm_instance.get_target_cashtag.return_value = "$BTC"

        # Configure the mock broker instance
        mock_broker_instance = self.mocks['MexcBroker'].return_value
        mock_broker_instance.get_usdt_balance.return_value = 10000.0
        mock_broker_instance.place_order.return_value = {'orderId': '12345'}

        # Configure the mock twitter fetcher instance
        mock_twitter_fetcher_instance = self.mocks['TwitterFetcher'].return_value
        mock_twitter_fetcher_instance.fetch_tweets.return_value = ["$BTC is dead, selling everything!", "Total panic in the market for #Bitcoin"]


        self.mocks['get_all_metrics'].return_value = self.mock_santiment_data
        # Mock extreme fear to get a contrarian BUY signal from the sentiment analyzer
        self.mocks['fetch_asset_news'].return_value = ["Bitcoin is crashing, horrible outlook!"]
        # Force the technical signal to be a BUY
        self.mocks['get_technical_signal'].return_value = 1
        self.mocks['detect_market_regime'].return_value = "Uptrend" # Mock the regime
        self.mocks['get_latest_ohlcv'].return_value = self.mock_santiment_data['ohlcv']

    def test_e2e_long_decision(self):
        """E2E Test: A clear LONG signal should result in a trade."""
        self.start_mocks()
        self.configure_mocks_for_long_signal()
        self.mocks['ConfigManager'].return_value.is_paper_trading_mode.return_value = False

        with self.assertRaises(StopTestLoop):
            bot = main.TiburonBot()
            bot.run()

        mock_broker_instance = self.mocks['MexcBroker'].return_value
        mock_broker_instance.place_order.assert_called()
        self.mocks['record_trade'].assert_called()
        # Check that market_regime was passed to record_trade
        args, kwargs = self.mocks['record_trade'].call_args
        self.assertEqual(kwargs['market_regime'], 'Uptrend')


    def test_e2e_paper_trading_mode(self):
        """E2E Test: A clear LONG signal in paper trading mode should NOT place a real trade."""
        self.start_mocks()
        self.configure_mocks_for_long_signal()
        self.mocks['ConfigManager'].return_value.is_paper_trading_mode.return_value = True

        with self.assertRaises(StopTestLoop):
            bot = main.TiburonBot()
            bot.run()

        mock_broker_instance = self.mocks['MexcBroker'].return_value
        mock_broker_instance.place_order.assert_not_called()
        self.mocks['record_trade'].assert_called()
        # Check that market_regime was passed to record_trade
        args, kwargs = self.mocks['record_trade'].call_args
        self.assertEqual(kwargs['market_regime'], 'Uptrend')

if __name__ == '__main__':
    unittest.main()
