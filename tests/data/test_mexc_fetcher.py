import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
from src.data.mexc_fetcher import get_mexc_candles, get_ticker_price

class TestMexcFetcher(unittest.TestCase):

    @patch('src.data.mexc_fetcher.requests.get')
    def test_get_mexc_candles_success(self, mock_get):
        """Test successful MEXC data fetch."""
        # Setup mock
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None

        # Mock data: [timestamp, open, high, low, close, volume, ...]
        mock_data = [
            [1672531200000, "16500.0", "16600.0", "16400.0", "16550.0", "100.0", 1672534799999, "1655000.0"],
            [1672534800000, "16550.0", "16700.0", "16500.0", "16650.0", "150.0", 1672538399999, "2497500.0"]
        ]
        mock_response.json.return_value = mock_data
        mock_get.return_value = mock_response

        # Call function
        result = get_mexc_candles('BTCUSDT', interval='1h', limit=2)

        # Verify result
        self.assertIsInstance(result, pd.DataFrame)
        self.assertEqual(len(result), 2)
        self.assertEqual(result.iloc[0]['open'], 16500.0)
        self.assertEqual(result.iloc[1]['close'], 16650.0)

        # Verify columns
        expected_cols = ['open', 'high', 'low', 'close', 'volume']
        self.assertListEqual(list(result.columns), expected_cols)

        # Verify index
        self.assertEqual(str(result.index.tz), 'UTC')

        mock_get.assert_called_once()
        args, kwargs = mock_get.call_args
        self.assertIn('api.mexc.com/api/v3/klines', args[0])
        self.assertEqual(kwargs['params']['interval'], '60m') # mapped from 1h

    @patch('src.data.mexc_fetcher.requests.get')
    def test_get_mexc_candles_empty(self, mock_get):
        """Test empty response handling."""
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = []
        mock_get.return_value = mock_response

        result = get_mexc_candles('EMPTY', interval='1h')

        self.assertTrue(result.empty)
        self.assertIsInstance(result, pd.DataFrame)

    @patch('src.data.mexc_fetcher.requests.get')
    def test_get_mexc_candles_malformed(self, mock_get):
        """Test malformed response (missing columns)."""
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        # Not enough columns
        mock_data = [
            [1672531200000, "16500.0"] # Only 2 elements
        ]
        mock_response.json.return_value = mock_data
        mock_get.return_value = mock_response

        result = get_mexc_candles('MALFORMED')

        # Should catch "Unexpected data format" and return empty
        self.assertTrue(result.empty)

    @patch('src.data.mexc_fetcher.requests.get')
    def test_get_mexc_candles_exception(self, mock_get):
        """Test exception handling."""
        mock_get.side_effect = Exception("Network Error")

        result = get_mexc_candles('FAIL')

        self.assertTrue(result.empty)

    @patch('src.data.mexc_fetcher.requests.get')
    def test_get_ticker_price_success(self, mock_get):
        """Test successful MEXC ticker price fetch."""
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = { "symbol": "BTCUSDT", "price": "60000.00" }
        mock_get.return_value = mock_response

        price = get_ticker_price('BTCUSDT')

        self.assertEqual(price, 60000.0)
        mock_get.assert_called_once()

    @patch('src.data.mexc_fetcher.requests.get')
    def test_get_ticker_price_failure(self, mock_get):
        """Test failure cases for ticker price."""
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {} # Empty dict
        mock_get.return_value = mock_response

        price = get_ticker_price('BTCUSDT')
        self.assertEqual(price, 0.0)

    @patch('src.data.mexc_fetcher.requests.get')
    def test_get_ticker_price_exception(self, mock_get):
        """Test exception handling for ticker price."""
        mock_get.side_effect = Exception("Network Error")
        price = get_ticker_price('BTCUSDT')
        self.assertEqual(price, 0.0)
