import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
from src.data_ingestion import get_ohlc_data

class TestDataIngestion(unittest.TestCase):

    @patch('src.data_ingestion.CoinGeckoAPI')
    def test_get_ohlc_data_success(self, MockCoinGeckoAPI):
        """
        Test successful fetching and parsing of OHLC data by mocking the API call.
        """
        # 1. Setup the mock
        mock_api_instance = MagicMock()
        mock_ohlc_response = [
            [1672531200000, 16500, 16600, 16400, 16550],
            [1672617600000, 16550, 16700, 16500, 16650]
        ]
        mock_api_instance.get_coin_ohlc_by_id.return_value = mock_ohlc_response
        MockCoinGeckoAPI.return_value = mock_api_instance

        # 2. Call the function under test
        df = get_ohlc_data(coin_id='bitcoin', vs_currency='usd', days=2)

        # 3. Assertions
        # Check that the mocked method was called correctly
        mock_api_instance.get_coin_ohlc_by_id.assert_called_once_with(
            id='bitcoin', vs_currency='usd', days=2
        )

        # Check the DataFrame structure and content
        self.assertIsInstance(df, pd.DataFrame)
        self.assertEqual(len(df), 2)
        expected_columns = ['Open', 'High', 'Low', 'Close']
        self.assertListEqual(list(df.columns), expected_columns)
        self.assertEqual(df.index.name, 'Open_time')
        self.assertEqual(df.iloc[0]['Close'], 16550)
        self.assertEqual(df.iloc[1]['High'], 16700)

        # Check timestamp conversion
        self.assertEqual(df.index[0], pd.to_datetime('2023-01-01 00:00:00'))

    @patch('src.data_ingestion.CoinGeckoAPI')
    def test_get_ohlc_data_api_returns_empty(self, MockCoinGeckoAPI):
        """
        Test the case where the API returns an empty list.
        """
        # 1. Setup the mock
        mock_api_instance = MagicMock()
        mock_api_instance.get_coin_ohlc_by_id.return_value = []
        MockCoinGeckoAPI.return_value = mock_api_instance

        # 2. Call the function and assert it raises a ValueError
        with self.assertRaises(ValueError):
            get_ohlc_data(coin_id='bitcoin', vs_currency='usd', days=0)


if __name__ == '__main__':
    unittest.main()
