import unittest
import os
import shutil
import pandas as pd
import numpy as np
import concurrent.futures
from unittest.mock import MagicMock, patch
from src.backtesting.engine import BacktestEngine
from src.learning.parameter_optimizer import StrategyParameterOptimizer

class TestIntegrationGenetic(unittest.TestCase):
    def setUp(self):
        self.data_dir = "test_data_genetic"
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

        self.csv_path = os.path.join(self.data_dir, "test_ocean.csv")
        self.db_path = os.path.join(self.data_dir, "test_lair.db")

        # Generate dummy data sufficient for backtest
        # Needs enough history for SMA(200)
        dates = pd.date_range(start="2023-01-01", periods=400, freq="1h")
        data = {
            "open": np.random.rand(400) * 100 + 20000,
            "high": np.random.rand(400) * 100 + 20100,
            "low": np.random.rand(400) * 100 + 19900,
            "close": np.random.rand(400) * 100 + 20000,
            "volume": np.random.rand(400) * 1000,
            "ethereum_close": np.random.rand(400) * 10 + 1500,
            "fear_greed": np.random.randint(0, 100, 400),
            "exchange_inflow": np.random.rand(400) * 100,
            "exchange_outflow": np.random.rand(400) * 100,
            "funding_rates_aggregated": np.random.randn(400) * 0.01,
            "sentiment_balance_total": np.random.randn(400)
        }
        df = pd.DataFrame(data, index=dates)
        df.to_csv(self.csv_path)

        # Initialize real engine (it will try to connect to DB, but we provide empty one)
        self.engine = BacktestEngine(data_path=self.csv_path, db_path=self.db_path)

    def tearDown(self):
        if os.path.exists(self.data_dir):
            shutil.rmtree(self.data_dir)
        # Clean up any other files if needed

    def test_full_optimization_cycle(self):
        """
        Test that StrategyParameterOptimizer can run a full cycle with the BacktestEngine
        without crashing and return valid parameters.
        """
        # Patch ProcessPoolExecutor to use ThreadPoolExecutor to allow pickling of mocks/local objects
        with patch('src.learning.parameter_optimizer.concurrent.futures.ProcessPoolExecutor', side_effect=concurrent.futures.ThreadPoolExecutor):
            # Initialize Optimizer with small population for speed
            optimizer = StrategyParameterOptimizer(
                backtest_engine=self.engine,
                population_size=4,
                generations=2,
                mutation_rate=0.1
            )

            # Run optimization
            # Note: Returns (best_params, best_fitness, metrics)
            best_params, best_fitness, metrics = optimizer.optimize(regime="Uptrend")

            self.assertIsInstance(best_params, dict)
            self.assertIsInstance(best_fitness, float)

            # Check keys
            expected_keys = ["rsi_len", "sma_len", "bband_len", "confluence_n_signals"]
            for key in expected_keys:
                self.assertIn(key, best_params)

            # Check ranges
            self.assertTrue(7 <= best_params["rsi_len"] <= 21)
            self.assertTrue(10 <= best_params["sma_len"] <= 200)

        def test_optimizer_mechanics(self):
            """
            Test that the optimizer logic correctly prefers higher fitness scores
            by mocking the backtest engine results.
            """
            # Patch ProcessPoolExecutor to use ThreadPoolExecutor
            with patch('src.learning.parameter_optimizer.concurrent.futures.ProcessPoolExecutor', side_effect=concurrent.futures.ThreadPoolExecutor):
                
                # We must patch the BacktestEngine CLASS inside the optimizer module
                # so that _evaluate_fitness_isolated instantiates our mock
                with patch('src.learning.parameter_optimizer.BacktestEngine') as MockEngineClass:
                    mock_engine_instance = MockEngineClass.return_value
                    mock_engine_instance.df = MagicMock()
                    mock_engine_instance.df.__len__.return_value = 50
                    
                    # Define side effect for the mock instance's run method
                    def side_effect_run(**kwargs):
                        strategy_params_overrides = kwargs.get('strategy_params_overrides')
                        regime_key = list(strategy_params_overrides.keys())[0]
                        params = strategy_params_overrides[regime_key]
                        rsi_len = params.get("rsi_len", 0)
                        return {
                            "total_return": rsi_len,
                            "max_drawdown": 0,
                            "win_rate": 50,
                            "num_trades": 10
                        }
                    mock_engine_instance.run.side_effect = side_effect_run
    
                    optimizer = StrategyParameterOptimizer(
                        backtest_engine=mock_engine_instance,
                        population_size=4,
                        generations=2
                    )
    
                    best_params, best_fitness, metrics = optimizer.optimize(regime="TestRegime")
    
                    self.assertIsInstance(best_params, dict)
                    self.assertTrue(mock_engine_instance.run.called)
            # Check last call args
            call_args = mock_engine.run.call_args[1] # kwargs
            self.assertIn("strategy_params_overrides", call_args)
            overrides = call_args["strategy_params_overrides"]
            self.assertIn("TestRegime", overrides)
            self.assertIn("rsi_len", overrides["TestRegime"])

if __name__ == '__main__':
    unittest.main()
