import unittest
from unittest.mock import patch, MagicMock
import json
import requests
from src.signals.llm_analysis import LLMAnalyzer

class TestLLMAnalyzer(unittest.TestCase):
    def setUp(self):
        self.analyzer = LLMAnalyzer(model="test_model")

    @patch('src.signals.llm_analysis.os.path.exists')
    @patch('src.signals.llm_analysis.requests.post')
    def test_analyze_sentiment_clean_json(self, mock_post, mock_exists):
        # Setup mocks
        mock_exists.return_value = False # No mock file

        expected_response = {
            "score": 0.8,
            "decision": "BULLISH",
            "reasoning": "Positive news"
        }

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "response": json.dumps(expected_response)
        }
        mock_post.return_value = mock_response

        # Execute
        headlines = ["Bitcoin hits new high", "Adoption increases"]
        result = self.analyzer.analyze_sentiment("bitcoin", headlines)

        # Verify
        self.assertEqual(result['score'], 0.8)
        self.assertEqual(result['decision'], "BULLISH")
        self.assertEqual(result['reasoning'], "Positive news")

        # Verify call arguments
        args, kwargs = mock_post.call_args
        self.assertEqual(kwargs['json']['model'], "test_model")
        self.assertIn("Bitcoin hits new high", kwargs['json']['prompt'])

    @patch('src.signals.llm_analysis.os.path.exists')
    @patch('src.signals.llm_analysis.requests.post')
    def test_analyze_sentiment_markdown_json(self, mock_post, mock_exists):
        # Setup mocks
        mock_exists.return_value = False

        json_content = json.dumps({
            "score": -0.5,
            "decision": "BEARISH",
            "reasoning": "Negative news"
        })

        # Ollama often wraps JSON in markdown blocks
        raw_response = f"Here is the analysis:\n```json\n{json_content}\n```"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "response": raw_response
        }
        mock_post.return_value = mock_response

        # Execute
        result = self.analyzer.analyze_sentiment("bitcoin", ["Bad news"])

        # Verify parsing works
        self.assertEqual(result['score'], -0.5)
        self.assertEqual(result['decision'], "BEARISH")

    @patch('src.signals.llm_analysis.os.path.exists')
    @patch('src.signals.llm_analysis.requests.post')
    def test_network_failure_fallback(self, mock_post, mock_exists):
        mock_exists.return_value = False

        # Simulate network error
        mock_post.side_effect = requests.exceptions.Timeout("Connection timed out")

        # Execute
        result = self.analyzer.analyze_sentiment("bitcoin", ["News"])

        # Verify fallback
        self.assertEqual(result['decision'], "NEUTRAL")
        self.assertEqual(result['score'], 0.0)
        self.assertEqual(result['confidence'], 0)

    @patch('src.signals.llm_analysis.os.path.exists')
    @patch('src.signals.llm_analysis.requests.post')
    def test_malformed_json_fallback(self, mock_post, mock_exists):
        mock_exists.return_value = False

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "response": "This is not JSON at all."
        }
        mock_post.return_value = mock_response

        # Execute
        result = self.analyzer.analyze_sentiment("bitcoin", ["News"])

        # Verify fallback
        self.assertEqual(result['decision'], "NEUTRAL")
        self.assertEqual(result['score'], 0.0)
