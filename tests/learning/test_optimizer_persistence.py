import pytest
import os
import pickle
import pandas as pd
from unittest.mock import MagicMock, patch
from concurrent.futures import ThreadPoolExecutor
from src.learning.parameter_optimizer import StrategyParameterOptimizer

@pytest.fixture
def mock_backtest_engine():
    engine = MagicMock()
    # Setup df
    df = pd.DataFrame({'close': [1, 2, 3]}, index=pd.to_datetime(['2023-01-01', '2023-01-02', '2023-01-03']))
    engine.df = df

    # Setup run result
    engine.run.return_value = {
        "total_return": 10.0,
        "max_drawdown": 5.0
    }
    return engine

def test_cache_file_creation(mock_backtest_engine, tmp_path):
    """Verifies that the cache file is created after optimization."""
    # Force cache dir to be in tmp_path

    optimizer = StrategyParameterOptimizer(
        mock_backtest_engine,
        population_size=2,
        generations=1,
        elite_size=0
    )

    # Redirect cache path to tmp_path
    expected_cache_file = tmp_path / "test_cache.pkl"

    with patch.object(optimizer, '_get_cache_path', return_value=str(expected_cache_file)):
        with patch("concurrent.futures.ProcessPoolExecutor", side_effect=ThreadPoolExecutor):
            optimizer.optimize("Uptrend")

    assert expected_cache_file.exists()

    # Load and verify content
    with open(expected_cache_file, "rb") as f:
        cache = pickle.load(f)
    assert len(cache) > 0

def test_cache_loading(mock_backtest_engine, tmp_path):
    """Verifies that results are loaded from cache and backtest is not re-run."""
    optimizer = StrategyParameterOptimizer(
        mock_backtest_engine,
        population_size=1,
        generations=1, # Updated to 1 to ensure loop runs
        mutation_rate=0.0 # No mutation ensures same individual
    )

    cache_file = tmp_path / "test_cache_loading.pkl"

    # 1. Run first time to populate cache
    with patch.object(optimizer, '_get_cache_path', return_value=str(cache_file)):
        with patch("concurrent.futures.ProcessPoolExecutor", side_effect=ThreadPoolExecutor):
            # Mock evaluate to track calls
            with patch.object(optimizer, '_evaluate_fitness_isolated', return_value=50.0) as mock_eval:
                optimizer.optimize("Uptrend")
                assert mock_eval.call_count == 1 # 1 individual

    assert cache_file.exists()

    # 2. Run second time with SAME optimizer logic (new instance)
    optimizer2 = StrategyParameterOptimizer(
        mock_backtest_engine,
        population_size=1,
        generations=1,
        mutation_rate=0.0
    )

    # IMPORTANT: We need to ensure population is same.
    # Since it's random, let's seed or force population.
    # But caching works on individual level. If random.seed is constant?
    # Let's just patch _initialize_population to return specific individual.

    fixed_ind = {"rsi_len": 14}

    with patch.object(StrategyParameterOptimizer, '_initialize_population', return_value=[fixed_ind]):

        # Run 1
        with patch.object(optimizer, '_get_cache_path', return_value=str(cache_file)):
             with patch("concurrent.futures.ProcessPoolExecutor", side_effect=ThreadPoolExecutor):
                 with patch.object(optimizer, '_evaluate_fitness_isolated', return_value=50.0) as mock_eval1:
                     optimizer.optimize("Uptrend")
                     assert mock_eval1.call_count == 1

        # Run 2
        with patch.object(optimizer2, '_get_cache_path', return_value=str(cache_file)):
             with patch("concurrent.futures.ProcessPoolExecutor", side_effect=ThreadPoolExecutor):
                 with patch.object(optimizer2, '_evaluate_fitness_isolated', return_value=50.0) as mock_eval2:
                     optimizer2.optimize("Uptrend")
                     # Should be 0 calls because it hit the cache
                     assert mock_eval2.call_count == 0

def test_cache_invalidation_by_regime(mock_backtest_engine):
    """Verifies that different regimes produce different cache paths."""
    optimizer = StrategyParameterOptimizer(mock_backtest_engine)

    optimizer.current_regime = "Uptrend"
    sig_uptrend = optimizer._get_data_signature()

    optimizer.current_regime = "Downtrend"
    sig_downtrend = optimizer._get_data_signature()

    assert sig_uptrend != sig_downtrend

def test_cache_invalidation_by_data_length(mock_backtest_engine):
    """Verifies that changing data length changes signature."""
    optimizer = StrategyParameterOptimizer(mock_backtest_engine)
    optimizer.current_regime = "Uptrend"

    # Original DF len 3
    sig1 = optimizer._get_data_signature()

    # Modify DF
    mock_backtest_engine.df = pd.DataFrame({'close': [1, 2, 3, 4]}, index=pd.to_datetime(['2023-01-01', '2023-01-02', '2023-01-03', '2023-01-04']))
    sig2 = optimizer._get_data_signature()

    assert sig1 != sig2
