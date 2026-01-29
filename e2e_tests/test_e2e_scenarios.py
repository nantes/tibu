import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import io
import sys
import numpy as np

class StopTestLoop(BaseException):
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
                "derivatives": 1.0, "onchain": 1.0,
                "volatility": 1.0, "microstructure": 1.0, "echo": 1.0
            }
        }

        # Mock data designed to produce BUY signals from each layer
        self.mock_santiment_data = {
            "ohlcv": [{'datetime': '2025-08-24T00:00:00Z', 'open': 52000, 'close': 51000, 'high': 52000, 'low': 51000},
                      {'datetime': '2025-08-24T01:00:00Z', 'open': 51000, 'close': 50000, 'high': 51000, 'low': 50000}],
            "exchange_inflow": [{'datetime': f'2025-08-{10+i}T00:00:00Z', 'value': 100} for i in range(15)],
            "exchange_outflow": [{'datetime': f'2025-08-{10+i}T00:00:00Z', 'value': 100} for i in range(14)] + [{'datetime': '2025-08-24T00:00:00Z', 'value': 10000}]
        }

        self.patchers = {
            'ConfigManager': patch('src.main.ConfigManager'),
            'MexcBroker': patch('src.main.MexcBroker'),
            'SentimentAnalyzer': patch('src.main.SentimentAnalyzer'),
            'get_all_metrics': patch('src.main.get_all_metrics'),
            'get_funding_rate_history': patch('src.main.get_funding_rate_history'),
            'get_open_interest_history': patch('src.main.get_open_interest_history'),
            'get_technical_signal': patch('src.main.AnalysisEngine.get_technical_signal'),
            'get_derivatives_signal': patch('src.main.get_derivatives_signal'),
            'get_onchain_signal': patch('src.main.get_onchain_signal'),
            'get_microstructure_signal': patch('src.main.get_microstructure_signal'),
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
        mock_cm_instance = self.mocks['ConfigManager'].return_value
        mock_cm_instance.get_target_slug.return_value = self.mock_config['target_slug']
        mock_cm_instance.get_full_cycle_interval.return_value = self.mock_config['cycle_interval_seconds']
        mock_cm_instance.get_trading_mode.return_value = 'swing'
        mock_cm_instance.get_timeframes.return_value = {'primary': '1d', 'secondary': '1h'}
        mock_cm_instance.is_simulation_mode.return_value = False
        mock_cm_instance.is_light_cycle_enabled.return_value = False
        mock_cm_instance.get_weights_for_regime.return_value = {
            "technical": 1.5, "sentiment": 1.5, "derivatives": 1.5, "onchain": 1.5,
            "microstructure": 0.0, "echo": 0.0, "ecosystem": 0.0, "volatility": 0.0
        }
        mock_cm_instance.get_volatility_min_threshold.return_value = 0.0
        mock_cm_instance.get_volatility_max_threshold.return_value = 10.0
        mock_cm_instance.get_stop_loss_pct.return_value = 0.02
        mock_cm_instance.get_take_profit_pct.return_value = 0.04
        mock_cm_instance.get_risk_pct.return_value = 0.01
        mock_cm_instance.get_echo_similarity_threshold.return_value = 0.8
        mock_cm_instance.get_strategy_config.return_value = {'name': 'ConfluenceStrategy', 'params': {'confluence_threshold': 0.7}}
        mock_cm_instance.get_sma_periods.return_value = (50, 200)
        mock_cm_instance.get_target_cashtag.return_value = "$BTC"
        mock_cm_instance.get_mexc_symbol.return_value = "BTCUSDT"
        mock_cm_instance.get_bybit_symbol.return_value = "BTCUSDT"
        mock_cm_instance.get_stocktwits_symbol.return_value = "BTC.X"
        mock_cm_instance.get_sentiment_config.return_value = {
            "sources": ["newsapi", "stocktwits"],
            "weights": {"newsapi": 0.5, "stocktwits": 0.5},
            "frenzy_threshold": 3.0, "extreme_threshold": 0.5, "baseline_window": 200,
            "newsapi": {"query": "bitcoin"}, "stocktwits": {"limit": 30}
        }
        mock_cm_instance.get_microstructure_config.return_value = {
            'std_dev_multiplier': 2.5,
            'proximity_percent': 0.05
        }
        mock_cm_instance.config = {
            'liquidity_std_dev_multiplier': 2.5,
            'liquidity_proximity_percent': 0.05
        }

        mock_broker_instance = self.mocks['MexcBroker'].return_value
        mock_broker_instance.get_usdt_balance.return_value = 10000.0
        mock_broker_instance.place_order.return_value = {'orderId': '12345'}

        # Mock the sentiment analyzer to return a bullish signal
        mock_sa_instance = self.mocks['SentimentAnalyzer'].return_value
        mock_sa_instance.get_fused_sentiment.return_value = {"signal": 1, "fused_score": 0.8, "frenzy_mode_active": False}

        self.mocks['get_all_metrics'].return_value = self.mock_santiment_data
        # Price down, OI up, funding negative -> Bullish
        self.mocks['get_funding_rate_history'].return_value = [{'datetime': '2025-08-24T01:00:00Z', 'value': -0.1}]
        self.mocks['get_open_interest_history'].return_value = [{'datetime': '2025-08-24T00:00:00Z', 'value': 900}, {'datetime': '2025-08-24T01:00:00Z', 'value': 1000}]
        self.mocks['get_technical_signal'].return_value = 1
        self.mocks['get_derivatives_signal'].return_value = 1
        self.mocks['get_onchain_signal'].return_value = 1
        self.mocks['get_microstructure_signal'].return_value = 1
        self.mocks['detect_market_regime'].return_value = "Uptrend"
        self.mocks['get_latest_ohlcv'].return_value = self.mock_santiment_data['ohlcv']

    def test_e2e_long_decision(self):
        """E2E Test: A clear LONG signal should result in a trade."""
        self.start_mocks()
        self.configure_mocks_for_long_signal()
        self.mocks['ConfigManager'].return_value.is_paper_trading_mode.return_value = False

        bot = main.TiburonBot()
        # Inyectamos 10,000 USDT de sangre simulada en el broker fantasma.
        self.mocks['MexcBroker'].return_value.get_usdt_balance.return_value = 10000.0
        bot._run_analysis_cycle()

        mock_broker_instance = self.mocks['MexcBroker'].return_value
        mock_broker_instance.place_order.assert_called()
        self.mocks['record_trade'].assert_called()
        args, kwargs = self.mocks['record_trade'].call_args
        self.assertEqual(kwargs['market_regime'], 'Uptrend')


    def test_e2e_paper_trading_mode(self):
        """E2E Test: A clear LONG signal in paper trading mode should NOT place a real trade."""
        self.start_mocks()
        self.configure_mocks_for_long_signal()
        self.mocks['ConfigManager'].return_value.is_paper_trading_mode.return_value = True

        bot = main.TiburonBot()
        bot._run_analysis_cycle()

        mock_broker_instance = self.mocks['MexcBroker'].return_value
        mock_broker_instance.place_order.assert_not_called()
        self.mocks['record_trade'].assert_called()
        args, kwargs = self.mocks['record_trade'].call_args
        self.assertEqual(kwargs['market_regime'], 'Uptrend')

if __name__ == '__main__':
    unittest.main()
