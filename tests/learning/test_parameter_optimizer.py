import pytest
from unittest.mock import MagicMock, patch
from src.learning.parameter_optimizer import StrategyParameterOptimizer

@pytest.fixture
def mock_backtest_engine():
    engine = MagicMock()
    # Setup default return value for run
    engine.run.return_value = {
        "total_return": 10.0,
        "max_drawdown": 5.0,
        "win_rate": 60.0
    }
    return engine

def test_initialization(mock_backtest_engine):
    optimizer = StrategyParameterOptimizer(mock_backtest_engine)
    assert optimizer.backtest_engine == mock_backtest_engine
    assert optimizer.population_size == 10
    assert "rsi_len" in optimizer.param_ranges

def test_evaluate_fitness(mock_backtest_engine):
    optimizer = StrategyParameterOptimizer(mock_backtest_engine)
    optimizer.current_regime = "Uptrend"
    params = {"rsi_len": 14}

    # Positive return
    mock_backtest_engine.run.return_value = {
        "total_return": 10.0,
        "max_drawdown": 5.0 # 5% -> 0.05
    }
    score = optimizer._evaluate_fitness(params)

    # Assert run was called with correct overrides
    mock_backtest_engine.run.assert_called_with(
        strategy_params_overrides={"Uptrend": params},
        learning_enabled=False
    )

    # Score = 10 * (1 - 0.05) = 9.5
    assert score == 9.5

    # Negative return
    mock_backtest_engine.run.return_value = {
        "total_return": -10.0,
        "max_drawdown": 5.0
    }
    score = optimizer._evaluate_fitness(params)
    # Score = -10 * (1 + 0.05) = -10.5
    assert score == -10.5

def test_optimize_flow(mock_backtest_engine):
    optimizer = StrategyParameterOptimizer(
        mock_backtest_engine,
        population_size=4,
        generations=2,
        elite_size=1
    )

    best_params = optimizer.optimize("Uptrend")

    assert isinstance(best_params, dict)
    assert "rsi_len" in best_params
    # At least initial population + 2 generations
    assert mock_backtest_engine.run.call_count >= 4
