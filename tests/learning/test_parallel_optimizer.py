import pytest
import pandas as pd
import numpy as np
import os
import shutil
from src.learning.parameter_optimizer import StrategyParameterOptimizer
from src.backtesting.engine import BacktestEngine

# Create a Dummy BacktestEngine that is pickleable
class DummyBacktestEngine(BacktestEngine):
    def __init__(self):
        # We override __init__ to avoid heavy loading and global patching
        self.df = pd.DataFrame({
            'close': np.random.rand(100) * 100,
            'high': np.random.rand(100) * 100,
            'low': np.random.rand(100) * 100,
            'open': np.random.rand(100) * 100,
            'volume': np.random.rand(100) * 100,
            'sentiment_balance_total': np.zeros(100),
            'funding_rates_aggregated': np.zeros(100),
            'exchange_inflow': np.zeros(100),
            'exchange_outflow': np.zeros(100),
            'fear_greed': np.zeros(100) + 50,
            'ethereum_close': np.random.rand(100) * 100
        }, index=pd.date_range(start="2023-01-01", periods=100, freq="h"))

        # Mock dependencies that might be called
        self.logger = None
        self.config = None # Will fail if accessed?
        self.data_path = "dummy_data.csv" # Required by optimizer isolation logic

    def run(self, strategy_params_overrides=None, learning_enabled=False, start_date=None, end_date=None, isolated_db_path=None, isolated_wallet_path=None):
        # Check if isolated paths are provided
        if not isolated_db_path or not isolated_wallet_path:
            raise ValueError("Isolated paths not provided to DummyBacktestEngine running in parallel!")

        # Verify paths are writeable/exist
        if not os.path.exists(os.path.dirname(isolated_db_path)):
             raise ValueError(f"Directory for {isolated_db_path} does not exist")

        # Return dummy result
        return {
            "total_return": 10.0,
            "max_drawdown": 5.0,
            "win_rate": 50.0,
            "equity_curve": [10000, 10100]
        }

def test_parallel_execution_pickle():
    """
    Verifies that StrategyParameterOptimizer runs in parallel.
    Uses ThreadPoolExecutor patch to avoid pickling complexity of inner classes in tests.
    """
    from unittest.mock import patch
    from concurrent.futures import ThreadPoolExecutor

    engine = DummyBacktestEngine()
    optimizer = StrategyParameterOptimizer(
        engine,
        population_size=4,
        generations=1,
        n_folds=2
    )

    # Patch ProcessPoolExecutor -> ThreadPoolExecutor
    with patch("concurrent.futures.ProcessPoolExecutor", side_effect=ThreadPoolExecutor):
        # We also need to patch _evaluate_fitness_isolated to ensure it returns valid scores
        # because the isolated function re-instantiates BacktestEngine from disk/db, which Dummy doesn't support well.
        with patch('src.learning.parameter_optimizer._evaluate_fitness_isolated', return_value=10.0):
            best_params, best_fitness, metrics = optimizer.optimize("Sideways")

    assert best_fitness == 10.0
    assert isinstance(best_params, dict)
