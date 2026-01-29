import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import requests
from src.derivatives.bybit_fetcher import get_funding_rate_history, get_open_interest_history

class TestBybitFetcher(unittest.TestCase):

    @patch('requests.get')
    def test_get_funding_rate_history_success(self, mock_get):
        """Test successful fetching of funding rate history."""
        # Arrange
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "retCode": 0,
            "retMsg": "OK",
            "result": {
                "category": "linear",
                "list": [
                    {"symbol": "BTCUSDT", "fundingRate": "0.0001", "fundingRateTimestamp": "1672041600000"},
                    {"symbol": "BTCUSDT", "fundingRate": "0.0002", "fundingRateTimestamp": "1672012800000"}
                ]
            },
            "time": 1672051897447
        }
        mock_get.return_value = mock_response

        # Act
        data = get_funding_rate_history()

        # Assert
        self.assertEqual(len(data), 2)
        self.assertIsInstance(data, list)
        self.assertEqual(data[0]['value'], 0.0001)
        self.assertEqual(data[1]['value'], 0.0002)
        self.assertIn('datetime', data[0])

    @patch('requests.get')
    def test_get_open_interest_history_success(self, mock_get):
        """Test successful fetching of open interest history."""
        # Arrange
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "retCode": 0,
            "retMsg": "OK",
            "result": {
                "category": "linear",
                "list": [
                    {"openInterest": "1000", "timestamp": "1672041600000"},
                    {"openInterest": "2000", "timestamp": "1672038000000"}
                ]
            },
            "time": 1672051897447
        }
        mock_get.return_value = mock_response

        # Act
        data = get_open_interest_history()

        # Assert
        self.assertEqual(len(data), 2)
        self.assertIsInstance(data, list)
        self.assertEqual(data[0]['value'], 1000.0)
        self.assertEqual(data[1]['value'], 2000.0)
        self.assertIn('datetime', data[0])

    @patch('requests.get')
    def test_fetcher_handles_api_error(self, mock_get):
        """Test that fetchers return an empty list on API error."""
        # Arrange
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"retCode": 10001, "retMsg": "Invalid parameters"}
        mock_get.return_value = mock_response

        # Act
        funding_data = get_funding_rate_history()
        oi_data = get_open_interest_history()

        # Assert
        self.assertEqual(len(funding_data), 0)
        self.assertEqual(len(oi_data), 0)

    @patch('requests.get')
    def test_fetcher_handles_request_exception(self, mock_get):
        """Test that fetchers raise exception on requests.get exception after retries."""
        # Arrange
        mock_get.side_effect = requests.exceptions.RequestException("Connection error")

        # Act & Assert
        with self.assertRaises(requests.exceptions.RequestException):
            get_funding_rate_history()

        with self.assertRaises(requests.exceptions.RequestException):
            get_open_interest_history()

if __name__ == '__main__':
    unittest.main()
