import pytest
import json
import os
from unittest.mock import MagicMock, patch, call
from src.signals.llm_analysis import LLMAnalyzer, LLMProvider

@pytest.fixture
def mock_config_manager():
    with patch("src.signals.llm_analysis.ConfigManager") as mock:
        mock_instance = mock.return_value
        # Default mock for get_prompt to return a valid template string
        def get_prompt_side_effect(key, default=""):
            prompts = {
                "risk_analyst": "GESTOR DE RIESGOS: $asset $regime",
                "growth_analyst": "ANALISTA DE CRECIMIENTO: $asset",
                "portfolio_manager": "GESTOR DE PORTAFOLIO: $risk_analysis",
                "simple_analyst": "SIMPLE ANALYST: $asset",
                "sentiment_analyst": "SENTIMENT: $asset"
            }
            return prompts.get(key, default)

        mock_instance.get_prompt.side_effect = get_prompt_side_effect
        yield mock

@pytest.fixture
def mock_llm_provider():
    provider = MagicMock(spec=LLMProvider)
    provider.model = "mock-model"
    return provider

@pytest.fixture
def mock_os_path_exists():
    with patch("src.signals.llm_analysis.os.path.exists") as mock_exists:
        mock_exists.return_value = False
        yield mock_exists

def test_execute_reasoning_chain_success(mock_config_manager, mock_llm_provider, mock_os_path_exists):
    # Setup Config to return agentic mode
    mock_instance = mock_config_manager.return_value
    mock_instance.get_llm_config.return_value = {
        "provider": "ollama",
        "model": "llama3",
        "reasoning_mode": "agentic"
    }

    # Initialize Analyzer
    with patch("src.signals.llm_analysis.OllamaProvider", return_value=mock_llm_provider):
        analyzer = LLMAnalyzer()

    # Define mock responses for the 3 steps
    risk_response = {"risk_level": 7, "major_concerns": ["Overbought"], "bearish_scenarios": "Crash"}
    opp_response = {"opportunity_level": 3, "major_catalysts": ["None"], "bullish_scenarios": "None"}
    synthesis_response = {"decision": "SHORT", "confidence": 0.8, "reasoning": "Risk too high"}

    mock_llm_provider.generate.side_effect = [risk_response, opp_response, synthesis_response]

    context_data = {
        "asset": "bitcoin",
        "price": 50000,
        "regime": "Uptrend"
    }

    # Execute
    result = analyzer.execute_reasoning_chain(context_data)

    # Verify
    assert result["decision"] == "SHORT"
    assert result["confidence"] == 0.8
    assert mock_llm_provider.generate.call_count == 3

    # Verify prompts content (partial check)
    calls = mock_llm_provider.generate.call_args_list
    assert "GESTOR DE RIESGOS" in calls[0][0][0]
    assert "ANALISTA DE CRECIMIENTO" in calls[1][0][0]
    assert "GESTOR DE PORTAFOLIO" in calls[2][0][0]

def test_get_llm_signal_dispatch(mock_config_manager, mock_llm_provider, mock_os_path_exists):
    # Setup Config for Agentic Mode
    mock_instance = mock_config_manager.return_value
    mock_instance.get_llm_config.return_value = {
        "provider": "ollama",
        "reasoning_mode": "agentic"
    }

    with patch("src.signals.llm_analysis.OllamaProvider", return_value=mock_llm_provider):
        analyzer = LLMAnalyzer()

        # Mock execute_reasoning_chain directly to verify dispatch
        with patch.object(analyzer, 'execute_reasoning_chain') as mock_chain:
            mock_chain.return_value = {"decision": "TEST"}

            analyzer.get_llm_signal({})
            mock_chain.assert_called_once()

    # Setup Config for Simple Mode
    mock_instance.get_llm_config.return_value = {
        "provider": "ollama",
        "reasoning_mode": "simple"
    }

    with patch("src.signals.llm_analysis.OllamaProvider", return_value=mock_llm_provider):
        analyzer = LLMAnalyzer()

        # Mock _call_llm to verify dispatch
        with patch.object(analyzer, '_call_llm') as mock_call:
            mock_call.return_value = {"decision": "TEST"}

            analyzer.get_llm_signal({})
            mock_call.assert_called_once()

def test_execute_reasoning_chain_fallback(mock_config_manager, mock_llm_provider, mock_os_path_exists):
     # Setup Config
    mock_instance = mock_config_manager.return_value
    mock_instance.get_llm_config.return_value = {
        "provider": "ollama",
        "reasoning_mode": "agentic"
    }

    with patch("src.signals.llm_analysis.OllamaProvider", return_value=mock_llm_provider):
        analyzer = LLMAnalyzer()

    # Force a failure in the risk prompt generation to trigger the fallback logic in execute_reasoning_chain
    with patch.object(analyzer, '_generate_risk_analysis_prompt', side_effect=Exception("Prompt Fail")):

         mock_llm_provider.generate.return_value = {"decision": "FALLBACK_SUCCESS"}

         result = analyzer.execute_reasoning_chain({})

         assert result["decision"] == "FALLBACK_SUCCESS"
         # Verify that generate was called once (by the fallback)
         assert mock_llm_provider.generate.call_count == 1

def test_multi_model_debate(mock_config_manager, mock_os_path_exists):
    """
    Test that different providers are used for different steps in the chain.
    """
    # Setup Config with multi-model settings
    mock_instance = mock_config_manager.return_value
    mock_instance.get_llm_config.return_value = {
        "provider": "ollama",
        "model": "llama3",
        "reasoning_mode": "agentic",
        "agent_roles": {
            "risk_analyst": { "provider": "anthropic", "model": "claude-3-opus" },
            "growth_analyst": { "provider": "openai", "model": "gpt-4" },
            "portfolio_manager": { "provider": "ollama", "model": "llama3" }
        }
    }

    # Mock the providers classes
    with patch("src.signals.llm_analysis.AnthropicProvider") as MockAnthropic, \
         patch("src.signals.llm_analysis.OpenAIProvider") as MockOpenAI, \
         patch("src.signals.llm_analysis.OllamaProvider") as MockOllama:

        # Instantiate instances
        anthropic_instance = MockAnthropic.return_value
        anthropic_instance.model = "claude-3-opus"

        openai_instance = MockOpenAI.return_value
        openai_instance.model = "gpt-4"

        ollama_instance = MockOllama.return_value
        ollama_instance.model = "llama3"

        # Mock generate responses
        anthropic_instance.generate.return_value = {"risk_level": 8, "major_concerns": [], "bearish_scenarios": "Panic"}
        openai_instance.generate.return_value = {"opportunity_level": 2, "major_catalysts": [], "bullish_scenarios": "None"}
        ollama_instance.generate.return_value = {"decision": "SHORT", "confidence": 0.9, "reasoning": "Bearish consensus"}

        analyzer = LLMAnalyzer()
        result = analyzer.execute_reasoning_chain({})

        # Verify correct providers were initialized
        MockAnthropic.assert_called_with(api_key=None, model="claude-3-opus")
        MockOpenAI.assert_called_with(api_key=None, model="gpt-4")
        # Ollama is called for default (init) and portfolio manager. Note: calls are cumulative.
        assert MockOllama.call_count >= 1

        # Verify generate calls on specific instances
        anthropic_instance.generate.assert_called_once()
        openai_instance.generate.assert_called_once()
        ollama_instance.generate.assert_called_once()

        assert result["decision"] == "SHORT"
