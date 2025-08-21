import unittest
from unittest.mock import patch, Mock
import requests
from src.microstructure.data_fetcher import get_ticker_data

class TestMicrostructureDataFetcher(unittest.TestCase):

    @patch('requests.get')
    def test_get_ticker_data_success(self, mock_get):
        """Test successful fetching of ticker data from Kraken."""
        # 1. Configure mock response
        mock_response = Mock()
        mock_kraken_payload = {
            "error": [],
            "result": {
                "XXBTZUSD": {
                    "a": ["29000.1", "1", "1.000"],
                    "b": ["28999.9", "1", "1.000"],
                }
            }
        }
        mock_response.json.return_value = mock_kraken_payload
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        # 2. Call the function
        data = get_ticker_data(pair='XBTUSD')

        # 3. Assertions
        mock_get.assert_called_once_with(
            "https://api.kraken.com/0/public/Ticker",
            params={'pair': 'XBTUSD'}
        )
        self.assertIsInstance(data, dict)
        self.assertIn('a', data)
        self.assertEqual(data['a'][0], "29000.1")

    @patch('requests.get')
    def test_get_ticker_data_api_error(self, mock_get):
        """Test that an empty dict is returned on Kraken API error."""
        mock_response = Mock()
        mock_response.json.return_value = {"error": ["EGeneral:Invalid arguments"]}
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        data = get_ticker_data(pair='XBTUSD')
        self.assertEqual(data, {})

    @patch('requests.get')
    def test_get_ticker_data_request_exception(self, mock_get):
        """Test that an empty dict is returned on a request exception."""
        mock_get.side_effect = requests.exceptions.RequestException("Connection error")

        data = get_ticker_data(pair='XBTUSD')
        self.assertEqual(data, {})

if __name__ == '__main__':
    unittest.main()
