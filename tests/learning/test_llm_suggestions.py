import pytest
from unittest.mock import MagicMock, patch
from src.learning.parameter_optimizer import StrategyParameterOptimizer
from src.signals.llm_analysis import LLMAnalyzer

def test_initialize_population_with_suggestions():
    # Mock BacktestEngine
    mock_backtest_engine = MagicMock()
    mock_backtest_engine.df = MagicMock()

    # Instantiate Optimizer with small population
    optimizer = StrategyParameterOptimizer(mock_backtest_engine, population_size=10)

    # Define Suggestions
    suggestions = {
        "rsi_len": [10, 12], # Narrow range compared to global (7, 21)
        "whale_event_reaction": "ignore" # Categorical override
    }

    # Initialize Population
    population = optimizer._initialize_population(suggestions=suggestions)

    # Verify Population Size
    assert len(population) == 10

    # Verify Bias (first 20% individuals should respect suggestions)
    bias_count = max(1, 10 // 5) # 2
    biased_individuals = population[:bias_count]

    for i, ind in enumerate(biased_individuals):
        # RSI should be between 10 and 12
        assert 10 <= ind["rsi_len"] <= 12, f"Individual {i} RSI {ind['rsi_len']} out of suggested bounds"
        # Whale reaction should be 'ignore'
        assert ind["whale_event_reaction"] == "ignore", f"Individual {i} failed categorical override"

@patch('src.signals.llm_analysis.ConfigManager')
@patch('src.signals.llm_analysis.LLMAnalyzer._initialize_provider')
def test_llm_analyzer_get_strategy_suggestions(mock_init_provider, mock_config_manager_cls):
    # Setup Mock Config
    mock_config_instance = mock_config_manager_cls.return_value
    mock_config_instance.get_llm_config.return_value = {"provider": "ollama"}
    mock_config_instance.get_prompt.return_value = "Test prompt for $regime"

    # Initialize Analyzer
    analyzer = LLMAnalyzer()

    # Mock _call_llm to avoid real API calls
    analyzer._call_llm = MagicMock(return_value={"rsi_len": [15, 20]})

    # Call method
    suggestions = analyzer.get_strategy_suggestions("Uptrend")

    # Verify
    assert suggestions == {"rsi_len": [15, 20]}
    analyzer._call_llm.assert_called_once()
    args, _ = analyzer._call_llm.call_args
    assert "Uptrend" in args[0] # Verify regime injection