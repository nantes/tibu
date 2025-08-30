import unittest
from unittest.mock import patch, MagicMock
import requests
from src.derivatives.coinglass_fetcher import get_coinglass_derivatives_data

class TestCoinglassFetcher(unittest.TestCase):

    @patch('src.derivatives.coinglass_fetcher.requests.get')
    def test_successful_fetch(self, mock_get):
        """Test successful fetching and parsing of data from Coinglass."""
        # Arrange
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "success": True,
            "code": "0",
            "msg": "Success",
            "data": [
                {"time": 1672531200000, "close": "0.0001"},
                {"time": 1672560000000, "close": "0.0002"}
            ]
        }
        mock_get.return_value = mock_response

        # Act
        data = get_coinglass_derivatives_data(symbol="BTC", api_key="dummy_key")

        # Assert
        self.assertEqual(mock_get.call_count, 2) # Once for funding, once for OI
        self.assertIn("funding_rate", data)
        self.assertIn("open_interest", data)
        self.assertEqual(len(data["funding_rate"]), 2)
        self.assertEqual(data["funding_rate"][0]['value'], 0.0001)
        self.assertEqual(data["open_interest"][1]['value'], 0.0002)

    @patch('src.derivatives.coinglass_fetcher.requests.get')
    def test_api_error_response(self, mock_get):
        """Test handling of an API error response (e.g., invalid key)."""
        # Arrange
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "success": False,
            "code": "10001",
            "msg": "Invalid API Key"
        }
        mock_get.return_value = mock_response

        # Act
        with self.assertLogs('src.derivatives.coinglass_fetcher', level='ERROR') as cm:
            data = get_coinglass_derivatives_data(symbol="BTC", api_key="invalid_key")
            self.assertIn("Coinglass API returned an error: Invalid API Key", cm.output[0])

        # Assert
        self.assertEqual(data["funding_rate"], [])
        self.assertEqual(data["open_interest"], [])

    @patch('src.derivatives.coinglass_fetcher.requests.get')
    def test_http_error_response(self, mock_get):
        """Test handling of an HTTP error (e.g., 500 server error)."""
        # Arrange
        mock_get.side_effect = requests.exceptions.RequestException("Server Error")

        # Act
        with self.assertLogs('src.derivatives.coinglass_fetcher', level='ERROR') as cm:
            data = get_coinglass_derivatives_data(symbol="BTC", api_key="dummy_key")
            self.assertIn("Error making request to Coinglass API", cm.output[0])

        # Assert
        self.assertEqual(data["funding_rate"], [])
        self.assertEqual(data["open_interest"], [])

    def test_missing_api_key(self):
        """Test that the function returns empty data if no API key is provided."""
        # Act
        with self.assertLogs('src.derivatives.coinglass_fetcher', level='ERROR') as cm:
            data = get_coinglass_derivatives_data(symbol="BTC", api_key=None)
            self.assertIn("Coinglass API key was not provided", cm.output[0])

        # Assert
        self.assertEqual(data["funding_rate"], [])
        self.assertEqual(data["open_interest"], [])

if __name__ == '__main__':
    unittest.main()
