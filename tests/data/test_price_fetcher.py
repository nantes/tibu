import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
from src.data.price_fetcher import get_live_price, get_price_history

class TestPriceFetcher(unittest.TestCase):

    @patch('src.data.price_fetcher.get_ticker_price')
    def test_get_live_price(self, mock_get_ticker):
        """Test get_live_price delegation."""
        mock_get_ticker.return_value = 12345.67

        price = get_live_price('BTCUSDT')

        self.assertEqual(price, 12345.67)
        mock_get_ticker.assert_called_once_with('BTCUSDT')

    @patch('src.data.price_fetcher.get_mexc_candles')
    def test_get_price_history_success(self, mock_get_candles):
        """Test get_price_history success and format."""
        # Setup mock DataFrame
        timestamps = pd.to_datetime([1672531200000, 1672534800000], unit='ms', utc=True)
        data = {
            'open': [100.0, 101.0],
            'high': [102.0, 103.0],
            'low': [99.0, 100.0],
            'close': [101.0, 102.0],
            'volume': [1000.0, 1100.0]
        }
        df = pd.DataFrame(data, index=timestamps)
        mock_get_candles.return_value = df

        # Call function
        result = get_price_history('BTCUSDT', interval='1h', limit=2)

        # Verify
        self.assertIsInstance(result, pd.Series)
        self.assertEqual(len(result), 2)
        self.assertEqual(result.iloc[0], 101.0)
        self.assertEqual(result.iloc[1], 102.0)
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(result.index))

        mock_get_candles.assert_called_once_with('BTCUSDT', interval='1h', limit=2)

    @patch('src.data.price_fetcher.get_mexc_candles')
    def test_get_price_history_empty(self, mock_get_candles):
        """Test get_price_history empty response."""
        mock_get_candles.return_value = pd.DataFrame()

        result = get_price_history('BTCUSDT')

        self.assertIsInstance(result, pd.Series)
        self.assertTrue(result.empty)

    @patch('src.data.price_fetcher.get_mexc_candles')
    def test_get_price_history_exception(self, mock_get_candles):
        """Test exception handling (mexc fetcher raises exception)."""
        mock_get_candles.side_effect = Exception("Some Error")

        result = get_price_history('BTCUSDT')

        self.assertIsInstance(result, pd.Series)
        self.assertTrue(result.empty)
