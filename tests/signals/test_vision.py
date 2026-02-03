import unittest
from unittest.mock import MagicMock, patch
import pandas as pd
from src.signals.vision import VisualCortex
from src.signals.llm_analysis import LLMAnalyzer

class TestVisualCortex(unittest.TestCase):
    def setUp(self):
        self.mock_llm = MagicMock(spec=LLMAnalyzer)
        self.mock_llm.repair_and_parse_json.return_value = {}
        self.cortex = VisualCortex(self.mock_llm)
        
        # Create dummy dataframe with correct columns for mplfinance (Capitalized)
        self.df = pd.DataFrame({
            'Open': [100, 101, 102] * 20,
            'High': [105, 106, 107] * 20,
            'Low': [95, 96, 97] * 20,
            'Close': [102, 103, 104] * 20,
            'Volume': [1000, 1500, 1200] * 20
        })
        # Add index
        self.df.index = pd.date_range(start='2023-01-01', periods=60, freq='h')

    @patch('src.signals.vision.plt')
    @patch('src.signals.vision.mpf.plot')
    @patch('src.signals.vision.requests.post')
    def test_analyze_pattern_bullish(self, mock_post, mock_mpf, mock_plt):
        # Mock successful API response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"response": "The chart is clearly bullish and rising."}
        mock_post.return_value = mock_response

        result = self.cortex.analyze_pattern(self.df, "BTCUSDT")
        
        self.assertEqual(result['signal'], "BULLISH")
        self.assertEqual(result['signal_value'], 1)
        self.assertIn("bullish", result['reasoning'].lower())

    @patch('src.signals.vision.plt')
    @patch('src.signals.vision.mpf.plot')
    @patch('src.signals.vision.requests.post')
    def test_analyze_pattern_api_failure(self, mock_post, mock_mpf, mock_plt):
        # Mock API failure (404 or connection error)
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_post.return_value = mock_response

        result = self.cortex.analyze_pattern(self.df, "BTCUSDT")
        
        self.assertEqual(result['pattern'], "Model Missing")
        self.assertEqual(result['signal'], "NEUTRAL")
        self.assertEqual(result['signal_value'], 0)

    def test_insufficient_data(self):
        empty_df = pd.DataFrame()
        result = self.cortex.analyze_pattern(empty_df, "BTCUSDT")
        self.assertEqual(result['pattern'], "Insufficient Data")

if __name__ == '__main__':
    unittest.main()
