import pytest
from unittest.mock import MagicMock, patch
from src.signals.llm_analysis import LLMAnalyzer

@pytest.fixture
def mock_config_manager():
    with patch('src.signals.llm_analysis.ConfigManager') as MockConfig:
        config_instance = MockConfig.return_value

        # Setup get_llm_config
        config_instance.get_llm_config.return_value = {
            "provider": "ollama",
            "model": "llama3",
            "reasoning_mode": "simple"
        }

        # Setup get_prompt
        def get_prompt_side_effect(key, default_text=""):
            prompts = {
                "risk_analyst": "Standard Risk Prompt",
                "risk_analyst_paranoid": "Paranoid Risk Prompt",
                "risk_analyst_rational": "Rational Risk Prompt",
                "growth_analyst": "Standard Growth Prompt",
                "growth_analyst_aggressive": "Aggressive Growth Prompt",
                "growth_analyst_sustainable": "Sustainable Growth Prompt"
            }
            return prompts.get(key, "")

        config_instance.get_prompt.side_effect = get_prompt_side_effect

        yield config_instance

def test_risk_analyst_prompt_selection(mock_config_manager):
    # Setup LLMAnalyzer
    # We patch environment variables or providers inside init if needed,
    # but here we mock ConfigManager which controls provider selection mostly.
    # We need to make sure _initialize_provider doesn't fail.
    # LLMAnalyzer init calls ConfigManager() which returns our mock.

    analyzer = LLMAnalyzer()

    context_data = {
        "regime": "Uptrend",
        "asset": "BTC"
    }

    # Case 1: No optimization overrides (Default)
    mock_config_manager.get_optimized_parameters.return_value = {}

    # Defaults to 'paranoid' in code if not found, so should fetch 'risk_analyst_paranoid'

    prompt = analyzer._generate_risk_analysis_prompt(context_data)

    # Check that it tried to get the paranoid prompt
    mock_config_manager.get_prompt.assert_any_call("risk_analyst_paranoid")
    assert "Paranoid Risk Prompt" in prompt

    # Case 2: Optimization set to 'rational'
    mock_config_manager.get_optimized_parameters.return_value = {
        "risk_analyst_style": "rational"
    }

    prompt = analyzer._generate_risk_analysis_prompt(context_data)

    mock_config_manager.get_prompt.assert_any_call("risk_analyst_rational")
    assert "Rational Risk Prompt" in prompt

def test_growth_analyst_prompt_selection(mock_config_manager):
    analyzer = LLMAnalyzer()

    context_data = {
        "regime": "Downtrend",
        "asset": "ETH"
    }

    # Case 1: Optimization set to 'sustainable'
    mock_config_manager.get_optimized_parameters.return_value = {
        "growth_analyst_style": "sustainable"
    }

    prompt = analyzer._generate_opportunity_analysis_prompt(context_data)

    mock_config_manager.get_prompt.assert_any_call("growth_analyst_sustainable")
    assert "Sustainable Growth Prompt" in prompt

def test_fallback_behavior(mock_config_manager):
    analyzer = LLMAnalyzer()

    context_data = {"regime": "Sideways"}

    # Unknown style
    mock_config_manager.get_optimized_parameters.return_value = {
        "risk_analyst_style": "unknown_style"
    }

    prompt = analyzer._generate_risk_analysis_prompt(context_data)

    # It should try 'risk_analyst_unknown_style', fail (return ""), and fallback to 'risk_analyst'

    # Check calls
    calls = [call.args[0] for call in mock_config_manager.get_prompt.call_args_list]
    assert "risk_analyst_unknown_style" in calls
    assert "risk_analyst" in calls

    assert "Standard Risk Prompt" in prompt
