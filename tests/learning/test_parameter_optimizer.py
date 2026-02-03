import pytest
import pandas as pd
from unittest.mock import MagicMock, patch, ANY
from concurrent.futures import ThreadPoolExecutor
from src.learning.parameter_optimizer import StrategyParameterOptimizer

@pytest.fixture
def mock_backtest_engine():
    engine = MagicMock()
    engine.data_path = "dummy.csv"
    # Setup default return value for run
    engine.run.return_value = {
        "total_return": 10.0,
        "max_drawdown": 5.0,
        "win_rate": 60.0
    }
    # Mock df
    df_mock = MagicMock()
    df_mock.empty = False
    df_mock.__len__.return_value = 50 
    engine.df = df_mock
    return engine

def test_initialization(mock_backtest_engine):
    optimizer = StrategyParameterOptimizer(mock_backtest_engine, population_size=10)
    assert optimizer.backtest_engine == mock_backtest_engine
    assert optimizer.population_size == 10
    assert "rsi_len" in optimizer.param_ranges

def test_evaluate_fitness(mock_backtest_engine):
    # Test the isolated function call logic
    with patch('src.learning.parameter_optimizer._evaluate_fitness_isolated', return_value=9.5) as mock_iso:
        optimizer = StrategyParameterOptimizer(mock_backtest_engine)
        score = optimizer._evaluate_fitness({"a": 1})
        assert score == 9.5
        mock_iso.assert_called_once()

def test_optimize_flow(mock_backtest_engine):
    optimizer = StrategyParameterOptimizer(
        mock_backtest_engine,
        population_size=4,
        generations=2,
        elite_size=1
    )

    # Patch ProcessPoolExecutor and global eval function
    with patch("concurrent.futures.ProcessPoolExecutor", side_effect=ThreadPoolExecutor):
        with patch('src.learning.parameter_optimizer._evaluate_fitness_isolated', return_value=10.0) as mock_eval:
            best_result = optimizer.optimize("Uptrend")

    assert isinstance(best_result, tuple)
    best_params, best_fitness, metrics = best_result
    assert best_fitness == 10.0
    # At least initial population (4) calls. Cache might prevent more.
    assert mock_eval.call_count >= 4

def test_categorical_parameters(mock_backtest_engine):
    optimizer = StrategyParameterOptimizer(mock_backtest_engine)
    # Inject dummy categorical range
    optimizer.param_ranges["dummy_categorical"] = ["A", "B", "C"]

    population = optimizer._initialize_population()

    for ind in population:
        assert ind["dummy_categorical"] in ["A", "B", "C"]

    optimizer.current_mutation_rate = 1.0
    ind = {"dummy_categorical": "A"}
    mutated = optimizer._mutate(ind)
    assert mutated["dummy_categorical"] in ["A", "B", "C"]

def test_adaptive_mutation(mock_backtest_engine):
    optimizer = StrategyParameterOptimizer(
        mock_backtest_engine,
        population_size=4,
        generations=2,
        mutation_rate=0.1,
        min_mutation_rate=0.01,
        max_mutation_rate=0.5
    )

    with patch("concurrent.futures.ProcessPoolExecutor", side_effect=ThreadPoolExecutor):
        # Constant fitness = Low Diversity -> Boost Mutation
        with patch('src.learning.parameter_optimizer._evaluate_fitness_isolated', return_value=10.0):
            optimizer.optimize("Uptrend")

    assert optimizer.current_mutation_rate >= 0.15

def test_caching_mechanism(mock_backtest_engine):
    optimizer = StrategyParameterOptimizer(
        mock_backtest_engine,
        population_size=2,
        generations=2,
        elite_size=2, # Clones allowed
        mutation_rate=0.0, # Clones guaranteed
        crossover_rate=0.0 
    )

    with patch("concurrent.futures.ProcessPoolExecutor", side_effect=ThreadPoolExecutor):
        with patch('src.learning.parameter_optimizer._evaluate_fitness_isolated', return_value=10.0) as mock_eval:
            optimizer.optimize("Uptrend")
            
            # Should only evaluate initial population (2)
            # Subsequent generations are cache hits
            assert mock_eval.call_count == 2