import unittest
from unittest.mock import MagicMock, patch
import pandas as pd
import os
import shutil
import tempfile
import sys

from src.learning.parameter_optimizer import StrategyParameterOptimizer
from src.backtesting.engine import BacktestEngine

class TestWhaleOptimization(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "test_backtest.db")

        dates = pd.date_range(start='2024-01-01', periods=100, freq='1h')
        self.df = pd.DataFrame({
            'open': [100.0] * 100,
            'high': [105.0] * 100,
            'low': [95.0] * 100,
            'close': [100.0] * 100,
            'volume': [1000.0] * 100,
            'exchange_inflow': [0.0] * 100,
            'exchange_outflow': [0.0] * 100,
            'funding_rates_aggregated': [0.0] * 100,
            'sentiment_balance_total': [0.0] * 100,
            'fear_greed': [50.0] * 100,
            'ethereum_close': [2000.0] * 100
        }, index=dates)

        # Inject Mock Methods to DataFrame for ta
        self.df.ta = MagicMock()
        self.df.ta.sma = MagicMock()
        self.df.ta.rsi = MagicMock()
        self.df.ta.bbands = MagicMock()
        self.df.ta.atr = MagicMock()

    def tearDown(self):
        import time
        import logging
        logging.shutdown()
        time.sleep(0.1)
        try:
            shutil.rmtree(self.test_dir)
        except Exception:
            pass

    def test_parameter_generation(self):
        """Verify that optimizer generates the new whale parameters."""
        mock_engine = MagicMock(spec=BacktestEngine)
        mock_engine.df = self.df

        optimizer = StrategyParameterOptimizer(mock_engine, population_size=5, generations=1)
        population = optimizer._initialize_population()

        for individual in population:
            self.assertIn('whale_shadow_threshold', individual)
            self.assertIn('whale_volatility_sensitivity', individual)
            self.assertTrue(2.0 <= individual['whale_shadow_threshold'] <= 5.0)
            self.assertTrue(0.1 <= individual['whale_volatility_sensitivity'] <= 1.0)

    @patch('src.backtesting.engine.pd.read_csv')
    @patch('src.backtesting.engine.os.path.exists')
    @patch('src.backtesting.engine.SimulationBroker')
    @patch('src.backtesting.engine.EchoAnalyzer')
    @patch('src.backtesting.engine.LLMMock')
    @patch('src.backtesting.engine.detect_market_regime', return_value="Sideways")
    @patch('src.backtesting.engine.get_normalized_atr', return_value=1.0)
    @patch('src.backtesting.engine.get_technical_signal', return_value=0)
    @patch('src.backtesting.engine.get_volatility_signal', return_value=1)
    @patch('src.backtesting.engine.get_fear_greed_signal', return_value=0)
    @patch('src.backtesting.engine.calculate_position_size', return_value=0)
    @patch('src.backtesting.engine.record_trade')
    @patch('src.backtesting.engine.os.remove')
    def test_backtest_execution(self, mock_remove, mock_record, mock_pos, mock_fg, mock_vol, mock_tech, mock_atr, mock_regime, mock_llm, mock_echo, mock_broker, mock_exists, mock_read_csv):

        # Setup mocks
        def exists_side_effect(path):
            path_str = str(path)
            if "dummy.csv" in path_str:
                return True
            if "data" == path_str or "data/" in path_str:
                return True # Assume data dir exists
            return False
        mock_exists.side_effect = exists_side_effect

        mock_read_csv.return_value = self.df

        # Create engine
        engine = BacktestEngine(data_path="dummy.csv", db_path=self.db_path)
        engine.df = self.df # Inject DF directly

        # Mock Config
        engine.config = MagicMock()
        engine.config.get_volatility_min_threshold.return_value = 0.5
        engine.config.get_volatility_max_threshold.return_value = 5.0
        engine.config.get_atr_length.return_value = 14
        engine.config.get_sma_periods.return_value = (10, 50)
        engine.config.get_threshold_pct.return_value = 0.05
        engine.config.get_weights_for_regime.return_value = {'whale_alert': 1.0}
        engine.config.get_optimized_parameters.return_value = {}
        engine.config.get_strategy_config.return_value = {"name": "ConfluenceStrategy"}
        engine.config.get_echo_similarity_threshold.return_value = 0.8
        engine.config.use_dynamic_risk.return_value = False
        engine.config.get_stop_loss_pct.return_value = 0.02
        engine.config.get_take_profit_pct.return_value = 0.04
        engine.config.get_risk_pct.return_value = 0.01

        # Mock Strategy Map
        mock_strategy = MagicMock()
        mock_strategy.analyze.return_value = "NEUTRAL"

        # Mock Broker instance properly
        mock_broker_instance = mock_broker.return_value
        mock_broker_instance.get_usdt_balance.return_value = 10000.0
        mock_broker_instance._read_wallet.return_value = {'assets': {}}
        mock_broker_instance.place_order.return_value = {'status': 'FILLED'}

        with patch.dict('src.backtesting.engine.STRATEGY_MAP', {"ConfluenceStrategy": MagicMock(return_value=mock_strategy)}):
             try:
                 engine.run(strategy_params_overrides={'Sideways': {'whale_shadow_threshold': 3.0}})
             except Exception as e:
                 self.fail(f"BacktestEngine.run raised exception: {e}")

if __name__ == '__main__':
    unittest.main()
