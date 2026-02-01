import unittest
from unittest.mock import patch, MagicMock
import json
import requests
from src.signals.llm_analysis import LLMAnalyzer, OllamaProvider, OpenAIProvider, LLMProvider

class TestLLMProviders(unittest.TestCase):
    @patch('src.signals.llm_analysis.requests.post')
    def test_ollama_provider_generate(self, mock_post):
        provider = OllamaProvider(base_url="http://test", model="llama3")

        expected_response = {"decision": "LONG"}
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"response": json.dumps(expected_response)}
        mock_post.return_value = mock_response

        result = provider.generate("prompt")
        self.assertEqual(result, expected_response)

        # Verify call args
        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], "http://test")
        self.assertEqual(kwargs['json']['model'], "llama3")
        self.assertEqual(kwargs['json']['prompt'], "prompt")

    @patch('src.signals.llm_analysis.requests.post')
    def test_openai_provider_generate(self, mock_post):
        provider = OpenAIProvider(api_key="sk-test", model="gpt-4")

        expected_content = json.dumps({"decision": "SHORT"})
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": expected_content}}]
        }
        mock_post.return_value = mock_response

        result = provider.generate("prompt")
        self.assertEqual(result, {"decision": "SHORT"})

        args, kwargs = mock_post.call_args
        self.assertEqual(kwargs['headers']['Authorization'], "Bearer sk-test")
        self.assertEqual(kwargs['json']['model'], "gpt-4")
        self.assertEqual(kwargs['json']['messages'][1]['content'], "prompt")
        self.assertEqual(kwargs['json']['response_format']['type'], "json_object")

class TestLLMAnalyzer(unittest.TestCase):
    def setUp(self):
        # We need to mock ConfigManager to return predictable config
        self.config_patcher = patch('src.signals.llm_analysis.ConfigManager')
        self.MockConfigManager = self.config_patcher.start()
        self.mock_config_instance = self.MockConfigManager.return_value
        self.mock_config_instance.get_prompt.return_value = "Analyze ${asset}..."

    def tearDown(self):
        self.config_patcher.stop()

    def test_init_ollama_default(self):
        self.mock_config_instance.get_llm_config.return_value = {}
        analyzer = LLMAnalyzer()
        self.assertIsInstance(analyzer.provider, OllamaProvider)
        # Default model logic:
        # 1. Config "model" (default "llama3")
        # 2. Ollama config "model" (default to 1)
        self.assertEqual(analyzer.provider.model, "llama3")

    def test_init_openai(self):
        self.mock_config_instance.get_llm_config.return_value = {
            "provider": "openai",
            "openai": {"api_key": "sk-test", "model": "gpt-4"}
        }
        analyzer = LLMAnalyzer()
        self.assertIsInstance(analyzer.provider, OpenAIProvider)
        self.assertEqual(analyzer.provider.model, "gpt-4")
        self.assertEqual(analyzer.provider.api_key, "sk-test")

    @patch('src.signals.llm_analysis.os.path.exists')
    def test_analyze_delegates_to_provider(self, mock_exists):
        mock_exists.return_value = False # No mock file

        self.mock_config_instance.get_llm_config.return_value = {}
        analyzer = LLMAnalyzer()

        # Mock the provider instance directly
        analyzer.provider = MagicMock(spec=LLMProvider)
        analyzer.provider.model = "mock-model"
        analyzer.provider.generate.return_value = {"decision": "NEUTRAL"}

        result = analyzer.get_llm_signal({})

        self.assertEqual(result.get("decision"), "NEUTRAL")
        analyzer.provider.generate.assert_called_once()

    @patch('src.signals.llm_analysis.os.path.exists')
    @patch('builtins.open', new_callable=unittest.mock.mock_open, read_data='{"decision": "MOCK"}')
    def test_mock_file_override(self, mock_file, mock_exists):
        mock_exists.return_value = True

        self.mock_config_instance.get_llm_config.return_value = {}
        analyzer = LLMAnalyzer()
        # Ensure provider is NOT called
        analyzer.provider = MagicMock()

        result = analyzer.get_llm_signal({})

        self.assertEqual(result.get("decision"), "MOCK")
        analyzer.provider.generate.assert_not_called()
