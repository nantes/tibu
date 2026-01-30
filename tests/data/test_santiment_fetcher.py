import unittest
from unittest.mock import patch, MagicMock
from san.error import SanError
from src.data.santiment_fetcher import get_all_metrics, get_batch_metrics

class TestSantimentFetcher(unittest.TestCase):

    def setUp(self):
        """Set up common mock data for reuse."""
        # Mock combined response for single asset
        self.mock_combined_response = {
            "ohlcv_0": [
                {"datetime": "2023-01-01T00:00:00Z", "openPriceUsd": 10, "highPriceUsd": 12, "lowPriceUsd": 9, "closePriceUsd": 11}
            ],
            "sentiment_0": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 0.5}]},
            "inflow_0": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 1000}]},
            "outflow_0": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 500}]}
        }

    @patch('src.data.santiment_fetcher.san.graphql.execute_gql')
    @patch('src.data.santiment_fetcher.os.getenv')
    def test_full_successful_fetch(self, mock_getenv, mock_execute_gql):
        """Test the successful fetching of all metrics via a single optimized query."""
        # Arrange
        mock_getenv.return_value = "dummy_api_key"
        # Note: get_all_metrics calls get_batch_metrics which uses aliased response
        mock_execute_gql.return_value = self.mock_combined_response

        # Act
        data = get_all_metrics(slug="bitcoin")

        # Assert
        self.assertEqual(mock_execute_gql.call_count, 1)
        self.assertIn('ohlcv', data)
        self.assertIn('sentiment_balance', data)
        self.assertIn('exchange_inflow', data)
        self.assertIn('exchange_outflow', data)
        self.assertEqual(data['ohlcv'][0]['close'], 11)
        self.assertEqual(data['exchange_outflow'][0]['value'], 500)

    @patch('src.data.santiment_fetcher.san.graphql.execute_gql')
    @patch('src.data.santiment_fetcher.os.getenv')
    def test_batch_fetch_success(self, mock_getenv, mock_execute_gql):
        """Test successful batch fetching for multiple slugs."""
        mock_getenv.return_value = "dummy_api_key"

        # Mock response for batch fetch of ['bitcoin', 'ethereum']
        mock_execute_gql.return_value = {
            "ohlcv_0": [{"datetime": "2023-01-01T00:00:00Z", "openPriceUsd": 100, "closePriceUsd": 110}],
            "sentiment_0": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 0.5}]},
            "inflow_0": {"timeseriesData": []},
            "outflow_0": {"timeseriesData": []},
            "whale_100k_0": {"timeseriesData": []},
            "whale_1m_0": {"timeseriesData": []},

            "ohlcv_1": [{"datetime": "2023-01-01T00:00:00Z", "openPriceUsd": 200, "closePriceUsd": 210}],
            "sentiment_1": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 0.8}]},
            "inflow_1": {"timeseriesData": []},
            "outflow_1": {"timeseriesData": []},
            "whale_100k_1": {"timeseriesData": []},
            "whale_1m_1": {"timeseriesData": []},
        }

        slugs = ['bitcoin', 'ethereum']
        results = get_batch_metrics(slugs)

        self.assertEqual(mock_execute_gql.call_count, 1)
        self.assertEqual(len(results), 2)

        self.assertIn('bitcoin', results)
        self.assertIn('ethereum', results)

        self.assertEqual(results['bitcoin']['ohlcv'][0]['close'], 110)
        self.assertEqual(results['ethereum']['ohlcv'][0]['close'], 210)

    @patch('src.data.santiment_fetcher.san.graphql.execute_gql')
    @patch('src.data.santiment_fetcher.os.getenv')
    def test_critical_failure_on_combined_fetch(self, mock_getenv, mock_execute_gql):
        """Test that the fetcher handles failure of the combined query by returning empty result."""
        # Arrange
        mock_getenv.return_value = "dummy_api_key"
        mock_execute_gql.side_effect = Exception("API Connection Error")

        # Act
        data = get_all_metrics(slug="bitcoin")

        # Assert
        # The retry decorator propagates the exception after retries are exhausted
        # But get_batch_metrics catches it and logs error.
        self.assertEqual(data, {})
        # Should be called more than once due to retries
        self.assertTrue(mock_execute_gql.call_count > 1)

    @patch('src.data.santiment_fetcher.os.getenv')
    def test_no_api_key(self, mock_getenv):
        """Test that it returns an empty dict if no API key is found."""
        mock_getenv.return_value = None
        data = get_all_metrics(slug="bitcoin")
        self.assertEqual(data, {})

if __name__ == '__main__':
    unittest.main()
