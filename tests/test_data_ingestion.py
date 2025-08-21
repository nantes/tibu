import unittest
from unittest.mock import patch, Mock
import pandas as pd
import requests
from src.data_ingestion import get_ohlc_data

class TestDataIngestion(unittest.TestCase):

    @patch('requests.get')
    def test_get_ohlc_data_success(self, mock_get):
        """Test successful fetching and parsing of OHLC data from Kraken."""
        # 1. Configure the mock response from requests.get
        mock_response = Mock()
        mock_kraken_payload = {
            "error": [],
            "result": {
                "XBTUSD": [
                    [1672531200, "16500.0", "16600.0", "16400.0", "16550.0", "16520.0", "1000.0", 1],
                    [1672617600, "16550.0", "16700.0", "16500.0", "16650.0", "16600.0", "1200.0", 1]
                ]
            }
        }
        mock_response.json.return_value = mock_kraken_payload
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        # 2. Call the function
        df = get_ohlc_data(pair='XBTUSD', interval=1440)

        # 3. Assertions
        mock_get.assert_called_once_with(
            "https://api.kraken.com/0/public/OHLC",
            params={'pair': 'XBTUSD', 'interval': 1440}
        )
        self.assertIsInstance(df, pd.DataFrame)
        self.assertEqual(len(df), 2)
        self.assertIn('Close', df.columns)
        self.assertEqual(df.iloc[0]['Close'], 16550.0)

    @patch('requests.get')
    def test_get_ohlc_data_api_error(self, mock_get):
        """Test that an empty DataFrame is returned on Kraken API error."""
        mock_response = Mock()
        mock_response.json.return_value = {"error": ["EGeneral:Invalid arguments"]}
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        df = get_ohlc_data(pair='XBTUSD')
        self.assertTrue(df.empty)

    @patch('requests.get')
    def test_get_ohlc_data_request_exception(self, mock_get):
        """Test that an empty DataFrame is returned on a request exception."""
        mock_get.side_effect = requests.exceptions.RequestException("Connection error")

        df = get_ohlc_data(pair='XBTUSD')
        self.assertTrue(df.empty)

    @patch('requests.get')
    def test_get_ohlc_data_no_pair_in_response(self, mock_get):
        """Test that an empty DataFrame is returned if the pair is not in the response."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "error": [],
            "result": {
                "ETHUSD": [] # Wrong pair
            }
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        df = get_ohlc_data(pair='XBTUSD')
        self.assertTrue(df.empty)

if __name__ == '__main__':
    unittest.main()
