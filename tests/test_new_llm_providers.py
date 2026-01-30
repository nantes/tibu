import pytest
import json
import os
from unittest.mock import MagicMock, patch, ANY
from src.signals.llm_analysis import AnthropicProvider, GeminiProvider, LLMAnalyzer

@pytest.fixture
def mock_anthropic_client():
    with patch("anthropic.Anthropic") as mock:
        yield mock

@pytest.fixture
def mock_genai():
    with patch("src.signals.llm_analysis.genai") as mock:
        yield mock

def test_anthropic_provider_generate(mock_anthropic_client):
    provider = AnthropicProvider(api_key="test-key", model="claude-3-opus")

    mock_instance = mock_anthropic_client.return_value
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text='{"decision": "LONG", "reasoning": "test"}')]
    mock_instance.messages.create.return_value = mock_message

    result = provider.generate("Test prompt")

    assert result["decision"] == "LONG"
    mock_instance.messages.create.assert_called_once()
    assert mock_instance.messages.create.call_args[1]["model"] == "claude-3-opus"

def test_anthropic_provider_extracts_json_from_markdown(mock_anthropic_client):
    provider = AnthropicProvider(api_key="test-key", model="claude-3-opus")

    mock_instance = mock_anthropic_client.return_value
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text='Here is the JSON:\n```json\n{"decision": "SHORT"}\n```')]
    mock_instance.messages.create.return_value = mock_message

    result = provider.generate("Test prompt")
    assert result["decision"] == "SHORT"

def test_gemini_provider_generate(mock_genai):
    provider = GeminiProvider(api_key="test-key", model="gemini-1.5-pro")

    mock_model_instance = mock_genai.GenerativeModel.return_value
    mock_response = MagicMock()
    mock_response.text = '{"decision": "NEUTRAL"}'
    mock_model_instance.generate_content.return_value = mock_response

    result = provider.generate("Test prompt")

    assert result["decision"] == "NEUTRAL"
    mock_model_instance.generate_content.assert_called_once()

def test_gemini_provider_fallback(mock_genai):
    provider = GeminiProvider(api_key="test-key", model="gemini-1.5-pro")

    mock_model_instance = mock_genai.GenerativeModel.return_value

    mock_response_success = MagicMock()
    mock_response_success.text = '```json\n{"decision": "LONG"}\n```'

    mock_model_instance.generate_content.side_effect = [Exception("JSON mode not supported"), mock_response_success]

    result = provider.generate("Test prompt")

    assert result["decision"] == "LONG"
    assert mock_model_instance.generate_content.call_count == 2

@patch("src.signals.llm_analysis.ConfigManager")
@patch.dict(os.environ, {"ANTHROPIC_API_KEY": "env-key-anthropic", "GEMINI_API_KEY": "env-key-gemini"})
def test_llm_analyzer_initialization(mock_config_manager, mock_anthropic_client, mock_genai):
    # Test Anthropic Initialization
    mock_instance = mock_config_manager.return_value
    mock_instance.get_llm_config.return_value = {
        "provider": "anthropic",
        "anthropic": {"model": "claude-3-sonnet"}
    }

    analyzer = LLMAnalyzer()
    assert isinstance(analyzer.provider, AnthropicProvider)
    assert analyzer.provider.model == "claude-3-sonnet"
    assert analyzer.provider.api_key == "env-key-anthropic"

    # Test Gemini Initialization
    mock_instance.get_llm_config.return_value = {
        "provider": "gemini",
        "gemini": {"model": "gemini-1.0-pro"}
    }

    analyzer = LLMAnalyzer()
    assert isinstance(analyzer.provider, GeminiProvider)
    assert analyzer.provider.model == "gemini-1.0-pro"
    assert analyzer.provider.api_key == "env-key-gemini"
