import unittest
from unittest.mock import patch, MagicMock, call
import logging
from san.error import SanError
from src.data_fetcher import get_all_metrics

class TestDataFetcherResilience(unittest.TestCase):

    def setUp(self):
        """Set up common mock data for reuse."""
        self.mock_ohlcv_response = {
            "ohlc": [
                {"datetime": "2023-01-01T00:00:00Z", "openPriceUsd": 10, "highPriceUsd": 12, "lowPriceUsd": 9, "closePriceUsd": 11}
            ]
        }
        self.mock_social_volume_response = {"getMetric": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 100}]}}
        self.mock_sentiment_balance_response = {"getMetric": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 0.5}]}}
        self.mock_exchange_inflow_response = {"getMetric": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 1000}]}}
        self.mock_exchange_outflow_response = {"getMetric": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 500}]}}

    @patch('src.data_fetcher.san.graphql.execute_gql')
    @patch('src.data_fetcher.os.getenv')
    def test_full_successful_fetch(self, mock_getenv, mock_execute_gql):
        """Test the successful fetching of all metrics via multiple queries."""
        # Arrange
        mock_getenv.return_value = "dummy_api_key"
        mock_execute_gql.side_effect = [
            self.mock_ohlcv_response,
            self.mock_social_volume_response,
            self.mock_sentiment_balance_response,
            self.mock_exchange_inflow_response,
            self.mock_exchange_outflow_response
        ]

        # Act
        data = get_all_metrics(slug="bitcoin")

        # Assert
        self.assertEqual(mock_execute_gql.call_count, 5)
        self.assertIn('ohlcv', data)
        self.assertIn('social_volume', data)
        self.assertIn('sentiment_balance', data)
        self.assertIn('exchange_inflow', data)
        self.assertIn('exchange_outflow', data)
        self.assertEqual(data['ohlcv'][0]['close'], 11)
        self.assertEqual(data['social_volume'][0]['value'], 100)
        self.assertEqual(data['exchange_outflow'][0]['value'], 500)

    @patch('src.data_fetcher.san.graphql.execute_gql')
    @patch('src.data_fetcher.os.getenv')
    def test_graceful_degradation_on_secondary_metric_failure(self, mock_getenv, mock_execute_gql):
        """Test that the fetcher continues if a non-critical metric fails."""
        # Arrange
        mock_getenv.return_value = "dummy_api_key"
        # Simulate a failure for 'social_volume_total'
        mock_execute_gql.side_effect = [
            self.mock_ohlcv_response,
            SanError("API limit reached for social_volume_total"),
            self.mock_sentiment_balance_response,
            self.mock_exchange_inflow_response,
            self.mock_exchange_outflow_response
        ]

        # Act
        with self.assertLogs('src.data_fetcher', level='WARNING') as cm:
            data = get_all_metrics(slug="bitcoin")
            # Assert that the warning was logged
            self.assertIn("Could not fetch Santiment metric 'social_volume_total'", cm.output[0])

        # Assert
        self.assertEqual(mock_execute_gql.call_count, 5)
        self.assertIn('ohlcv', data)
        self.assertEqual(data['ohlcv'][0]['close'], 11) # Critical data is present
        self.assertIn('social_volume', data)
        self.assertEqual(data['social_volume'], []) # Failed metric has a safe default value
        self.assertIn('sentiment_balance', data)
        self.assertEqual(data['sentiment_balance'][0]['value'], 0.5) # Other metrics are present

    @patch('src.data_fetcher.san.graphql.execute_gql')
    @patch('src.data_fetcher.os.getenv')
    def test_critical_failure_on_ohlcv_failure(self, mock_getenv, mock_execute_gql):
        """Test that the fetcher aborts if the critical OHLCV query fails."""
        # Arrange
        mock_getenv.return_value = "dummy_api_key"
        # Simulate a failure for the first, critical query
        mock_execute_gql.side_effect = SanError("Invalid API Key")

        # Act
        with self.assertLogs('src.data_fetcher', level='CRITICAL') as cm:
            data = get_all_metrics(slug="bitcoin")
            # Assert that the critical error was logged
            self.assertIn("Could not fetch CRITICAL metric OHLCV", cm.output[0])

        # Assert
        self.assertEqual(mock_execute_gql.call_count, 1) # Should not attempt other queries
        self.assertEqual(data, {}) # Should return an empty dict, causing the cycle to abort

    @patch('src.data_fetcher.os.getenv')
    def test_no_api_key(self, mock_getenv):
        """Test that it returns an empty dict if no API key is found."""
        mock_getenv.return_value = None
        data = get_all_metrics(slug="bitcoin")
        self.assertEqual(data, {})

if __name__ == '__main__':
    unittest.main()
