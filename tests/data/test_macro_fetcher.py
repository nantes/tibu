import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
from src.data.macro_fetcher import get_macro_history

class TestMacroFetcher(unittest.TestCase):

    @patch('src.data.macro_fetcher.yf.Ticker')
    def test_get_macro_history_success(self, mock_ticker):
        """Test successful macro data fetch."""
        # Setup mock
        mock_instance = mock_ticker.return_value

        # Create a sample DataFrame
        dates = pd.date_range(start='2023-01-01', periods=5, freq='D')
        data = {
            'Open': [100, 101, 102, 103, 104],
            'High': [105, 106, 107, 108, 109],
            'Low': [95, 96, 97, 98, 99],
            'Close': [102, 103, 104, 105, 106],
            'Volume': [1000, 1100, 1200, 1300, 1400]
        }
        mock_df = pd.DataFrame(data, index=dates)
        mock_instance.history.return_value = mock_df

        # Call function
        result = get_macro_history('^GSPC', period='1mo', interval='1d')

        # Verify result
        self.assertIsInstance(result, pd.Series)
        self.assertEqual(len(result), 5)
        self.assertEqual(result.iloc[0], 102)
        # Verify timezone conversion (mock input was naive, should be localized to UTC)
        self.assertEqual(str(result.index.tz), 'UTC')

        mock_ticker.assert_called_with('^GSPC')
        mock_instance.history.assert_called_with(period='1mo', interval='1d')

    @patch('src.data.macro_fetcher.yf.Ticker')
    def test_get_macro_history_empty(self, mock_ticker):
        """Test empty response handling."""
        mock_instance = mock_ticker.return_value
        mock_instance.history.return_value = pd.DataFrame()

        result = get_macro_history('INVALID', period='1mo', interval='1h')

        self.assertTrue(result.empty)
        self.assertIsInstance(result, pd.Series)

    @patch('src.data.macro_fetcher.yf.Ticker')
    def test_get_macro_fetcher_exception(self, mock_ticker):
        """Test exception handling (returns empty series)."""
        mock_instance = mock_ticker.return_value
        mock_instance.history.side_effect = Exception("API Error")

        result = get_macro_history('FAIL')

        self.assertTrue(result.empty)
        self.assertIsInstance(result, pd.Series)
