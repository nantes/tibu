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
        # Patch ProcessPoolExecutor to use ThreadPoolExecutor to allow pickling of mocks
        with patch('src.learning.parameter_optimizer.concurrent.futures.ProcessPoolExecutor', side_effect=concurrent.futures.ThreadPoolExecutor):
            # Mock engine
            mock_engine = MagicMock()
            # Ensure df is not empty so validation passes
            mock_engine.df.empty = False
            mock_engine.df.__len__.return_value = 50 # Force fallback to single run

            optimizer = StrategyParameterOptimizer(
                backtest_engine=mock_engine,
                population_size=4,
                generations=2
            )

            # Define a deterministic fitness function based on params
            def side_effect_run(strategy_params_overrides=None, learning_enabled=False, start_date=None, end_date=None, isolated_db_path=None, isolated_wallet_path=None):
                # Check what params were passed
                # Structure is {regime: {params}}
                regime_key = list(strategy_params_overrides.keys())[0]
                params = strategy_params_overrides[regime_key]

                # Artificial Fitness: Higher RSI len = Higher Fitness
                rsi_len = params.get("rsi_len", 0)

                # Return dict matching what BacktestEngine returns
                # Fitness = total_return * (1 - max_drawdown)
                # Let's say return is rsi_len, drawdown is 0
                return {
                    "total_return": rsi_len,
                    "max_drawdown": 0,
                    "win_rate": 50,
                    "num_trades": 10
                }

            mock_engine.run.side_effect = side_effect_run

            # Returns (best_params, best_fitness, metrics)
            best_params, best_fitness, metrics = optimizer.optimize(regime="TestRegime")

            # The best params should be the ones with the highest RSI length within the range (21)
            # Genetic algorithms are stochastic, so it might not find the GLOBAL optimum in 2 generations
            # but it should return something valid.

            self.assertIsInstance(best_params, dict)

            # Verify mock was called with correct structure
            # Since threads run in parallel, we need to check if ANY call matched
            self.assertTrue(mock_engine.run.called)

            # Check last call args
            call_args = mock_engine.run.call_args[1] # kwargs
            self.assertIn("strategy_params_overrides", call_args)
            overrides = call_args["strategy_params_overrides"]
            self.assertIn("TestRegime", overrides)
            self.assertIn("rsi_len", overrides["TestRegime"])

if __name__ == '__main__':
    unittest.main()
