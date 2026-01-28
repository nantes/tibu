import unittest
from unittest.mock import patch, MagicMock
from san.error import SanError
from src.data_fetcher import get_all_metrics

class TestDataFetcherResilience(unittest.TestCase):

    def setUp(self):
        """Set up common mock data for reuse."""
        # Bolt: Mock combined response
        self.mock_combined_response = {
            "ohlcv": [
                {"datetime": "2023-01-01T00:00:00Z", "openPriceUsd": 10, "highPriceUsd": 12, "lowPriceUsd": 9, "closePriceUsd": 11}
            ],
            "sentiment": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 0.5}]},
            "inflow": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 1000}]},
            "outflow": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 500}]}
        }

    @patch('src.data_fetcher.san.graphql.execute_gql')
    @patch('src.data_fetcher.os.getenv')
    def test_full_successful_fetch(self, mock_getenv, mock_execute_gql):
        """Test the successful fetching of all metrics via a single optimized query."""
        # Arrange
        mock_getenv.return_value = "dummy_api_key"
        mock_execute_gql.return_value = self.mock_combined_response

        # Act
        data = get_all_metrics(slug="bitcoin")

        # Assert
        # Bolt: Now it should be only 1 call
        self.assertEqual(mock_execute_gql.call_count, 1)
        self.assertIn('ohlcv', data)
        self.assertIn('sentiment_balance', data)
        self.assertIn('exchange_inflow', data)
        self.assertIn('exchange_outflow', data)
        self.assertEqual(data['ohlcv'][0]['close'], 11)
        self.assertEqual(data['exchange_outflow'][0]['value'], 500)

    @patch('src.data_fetcher.san.graphql.execute_gql')
    @patch('src.data_fetcher.os.getenv')
    def test_critical_failure_on_combined_fetch(self, mock_getenv, mock_execute_gql):
        """Test that the fetcher handles failure of the combined query."""
        # Arrange
        mock_getenv.return_value = "dummy_api_key"
        mock_execute_gql.side_effect = Exception("API Connection Error")

        # Act
        with self.assertLogs('src.data_fetcher', level='CRITICAL') as cm:
            data = get_all_metrics(slug="bitcoin")
            # Bolt: Check for the new error message
            self.assertIn("An error occurred during combined data fetch for bitcoin", cm.output[0])

        # Assert
        self.assertEqual(mock_execute_gql.call_count, 1)
        self.assertEqual(data, {})

    @patch('src.data_fetcher.os.getenv')
    def test_no_api_key(self, mock_getenv):
        """Test that it returns an empty dict if no API key is found."""
        mock_getenv.return_value = None
        data = get_all_metrics(slug="bitcoin")
        self.assertEqual(data, {})

if __name__ == '__main__':
    unittest.main()
