import unittest
from unittest.mock import patch, MagicMock, ANY
import pandas as pd
import numpy as np
import os
import shutil
import logging
import time
from src.backtesting.engine import BacktestEngine

class TestBacktestOverrides(unittest.TestCase):
    def setUp(self):
        self.data_dir = "test_data_overrides"
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

        self.csv_path = os.path.join(self.data_dir, "test_ocean.csv")
        self.db_path = os.path.join(self.data_dir, "test_lair.db")

        # Generate dummy data
        dates = pd.date_range(start="2023-01-01", periods=250, freq="1d") # 250 days to ensure enough for SMA 200
        data = {
            "open": np.random.rand(250) * 100 + 20000,
            "high": np.random.rand(250) * 100 + 20100,
            "low": np.random.rand(250) * 100 + 19900,
            "close": np.random.rand(250) * 100 + 20000,
            "volume": np.random.rand(250) * 1000,
            "ethereum_close": np.random.rand(250) * 10 + 1500,
            "fear_greed": np.random.randint(0, 100, 250),
            "exchange_inflow": np.random.rand(250) * 100,
            "exchange_outflow": np.random.rand(250) * 100,
            "funding_rates_aggregated": np.random.randn(250) * 0.01,
            "sentiment_balance_total": np.random.randn(250)
        }
        df = pd.DataFrame(data, index=dates)
        # Ensure some ATR data
        df['ATRr_14'] = np.random.rand(250) * 100

        df.to_csv(self.csv_path)

        self.engine = BacktestEngine(data_path=self.csv_path, db_path=self.db_path)

    def tearDown(self):
        logging.shutdown()
        time.sleep(0.1)
        if os.path.exists(self.data_dir):
            try:
                shutil.rmtree(self.data_dir)
            except Exception:
                pass # Ignore cleanup errors in overrides test

    @patch("src.backtesting.engine.get_volatility_signal")
    @patch("src.backtesting.engine.SimulationBroker")
    @patch("src.backtesting.engine.EchoAnalyzer")
    def test_volatility_override(self, mock_echo, mock_broker, mock_vol_signal):
        # Mock dependencies to avoid errors
        broker_instance = mock_broker.return_value
        broker_instance.get_usdt_balance.return_value = 10000.0
        broker_instance._read_wallet.return_value = {'assets': {}}
        mock_echo.return_value.generate_signal.return_value = 0
        mock_vol_signal.return_value = 0 # always return neutral to avoid side effects

        overrides = {
            'Uptrend': {
                'volatility_min_threshold': 1.11,
                'volatility_max_threshold': 9.99
            }
        }

        with patch("src.backtesting.engine.detect_market_regime", return_value='Uptrend'):
             self.engine.run(strategy_params_overrides=overrides, learning_enabled=False)

        # Check if get_volatility_signal was called with our overrides at least once
        mock_vol_signal.assert_called_with(ANY, 1.11, 9.99)

    @patch("src.backtesting.engine.SimulationBroker")
    @patch("src.backtesting.engine.EchoAnalyzer")
    def test_sl_tp_override(self, mock_echo, mock_broker):
        broker_instance = mock_broker.return_value
        broker_instance.get_usdt_balance.return_value = 10000.0
        broker_instance._read_wallet.return_value = {'assets': {}}

        overrides = {
            'Uptrend': {
                'sl_atr_multiplier': 5.0, # Large SL
                'tp_atr_multiplier': 1.0
            }
        }

        with patch("src.backtesting.engine.detect_market_regime", return_value='Uptrend'), \
             patch("src.backtesting.engine.calculate_position_size", return_value=1.0) as mock_calc_pos:

            # Force a LONG decision to trigger entry logic
            with patch("src.strategies.confluence.ConfluenceStrategy.analyze", return_value='LONG'):
                 self.engine.run(strategy_params_overrides=overrides, learning_enabled=False)

            # Verify calls happened
            self.assertTrue(mock_calc_pos.called)

    def test_config_wrapper_returns_overrides(self):
        self.engine.config.set_override("optimized_parameters", {'Uptrend': {'test_param': 123}})
        params = self.engine.config.get_optimized_parameters('Uptrend')
        self.assertEqual(params['test_param'], 123)
