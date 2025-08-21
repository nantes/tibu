import unittest
from unittest.mock import patch, Mock
import requests
from src.derivatives.data_fetcher import get_derivatives_data

class TestDerivativesDataFetcher(unittest.TestCase):

    @patch('requests.get')
    def test_get_derivatives_data_success(self, mock_get):
        """Test successful fetching and parsing of derivatives proxy data from Kraken."""
        # 1. Configure mock response
        mock_response = Mock()
        mock_kraken_payload = {
            "error": [],
            "result": {
                "XXBTZUSD": {
                    "a": ["29000.1", "1", "1.000"],
                    "b": ["28999.9", "1", "1.000"],
                    "c": ["29000.0", "0.001"],
                    "v": ["1000.123", "2000.456"],
                    "p": ["29100.0", "29200.0"],
                    "t": [123, 456],
                    "l": ["28000.0", "28500.0"],
                    "h": ["30000.0", "30500.0"],
                    "o": "29500.0"
                }
            }
        }
        mock_response.json.return_value = mock_kraken_payload
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        # 2. Call the function
        data = get_derivatives_data(pair='XBTUSD')

        # 3. Assertions
        mock_get.assert_called_once_with(
            "https://api.kraken.com/0/public/Ticker",
            params={'pair': 'XBTUSD'}
        )
        self.assertIsInstance(data, dict)
        self.assertIn('volume_data', data)
        self.assertEqual(data['volume_data'], ["1000.123", "2000.456"])
        self.assertEqual(data['open_price'], "29500.0")

    @patch('requests.get')
    def test_get_derivatives_data_api_error(self, mock_get):
        """Test that an empty dict is returned on Kraken API error."""
        mock_response = Mock()
        mock_response.json.return_value = {"error": ["EGeneral:Invalid arguments"]}
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        data = get_derivatives_data(pair='XBTUSD')
        self.assertEqual(data, {})

    @patch('requests.get')
    def test_get_derivatives_data_request_exception(self, mock_get):
        """Test that an empty dict is returned on a request exception."""
        mock_get.side_effect = requests.exceptions.RequestException("Connection error")

        data = get_derivatives_data(pair='XBTUSD')
        self.assertEqual(data, {})

if __name__ == '__main__':
    unittest.main()
