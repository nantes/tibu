import unittest
from unittest.mock import Mock
import pandas as pd
from src.data_ingestion import get_ohlc_data

class TestDataIngestion(unittest.TestCase):

    def test_get_ohlc_data_success(self):
        """Test successful fetching and parsing of OHLC data with a mock client."""
        # 1. Create a mock client
        mock_client = Mock()

        # 2. Configure the mock response
        mock_ohlc_response = [
            [1672531200000, 16500, 16600, 16400, 16550],
            [1672617600000, 16550, 16700, 16500, 16650]
        ]
        mock_client.get_coin_ohlc_by_id.return_value = mock_ohlc_response

        # 3. Call the function with the injected mock client
        df = get_ohlc_data(coin_id='bitcoin', vs_currency='usd', days=2, client=mock_client)

        # 4. Assertions
        mock_client.get_coin_ohlc_by_id.assert_called_once_with(
            id='bitcoin', vs_currency='usd', days=2
        )
        self.assertIsInstance(df, pd.DataFrame)
        self.assertEqual(len(df), 2)
        self.assertEqual(df.iloc[0]['Close'], 16550)

    def test_get_ohlc_data_api_returns_empty(self):
        """Test the case where the API returns an empty list."""
        mock_client = Mock()
        mock_client.get_coin_ohlc_by_id.return_value = []

        with self.assertRaises(ValueError):
            get_ohlc_data(coin_id='bitcoin', vs_currency='usd', days=0, client=mock_client)

if __name__ == '__main__':
    unittest.main()
