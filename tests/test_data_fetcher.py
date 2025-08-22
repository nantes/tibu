import unittest
from unittest.mock import patch, MagicMock
from src.data_fetcher import get_all_metrics

class TestDataFetcher(unittest.TestCase):

    @patch('src.data_fetcher.san.graphql.execute_gql')
    @patch('src.data_fetcher.os.getenv')
    def test_get_all_metrics_success(self, mock_getenv, mock_execute_gql):
        """Test successful fetching and parsing of all metrics from Santiment."""
        # 1. Setup mocks
        mock_getenv.return_value = "dummy_api_key"
        # This mock response simulates the actual GraphQL structure, with a
        # dedicated 'ohlc' field and aliased 'getMetric' fields.
        mock_execute_gql.return_value = {
            "ohlc": [
                {
                    "datetime": "2023-01-01T00:00:00Z",
                    "openPriceUsd": 10,
                    "highPriceUsd": 12,
                    "lowPriceUsd": 9,
                    "closePriceUsd": 11
                }
            ],
            "getMetric_0": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 2}]},
            "getMetric_1": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 3}]},
            "getMetric_2": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 4}]},
            "getMetric_3": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 5}]},
            "getMetric_4": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 6}]},
            "getMetric_5": {"timeseriesData": [{"datetime": "2023-01-01T00:00:00Z", "value": 7}]},
        }

        # 2. Call the function
        data = get_all_metrics(slug="bitcoin")

        # 3. Assertions
        self.assertTrue(mock_execute_gql.called)
        self.assertEqual(len(data), 7)
        # Check that the ohlcv data is correctly flattened
        self.assertEqual(data['ohlcv'][0]['datetime'], "2023-01-01T00:00:00Z")
        self.assertEqual(data['ohlcv'][0]['close'], 11)
        self.assertNotIn('openPriceUsd', data['ohlcv'][0]) # Check that key was renamed
        # Check other metrics
        self.assertEqual(data['open_interest'][0]['value'], 2)
        self.assertEqual(data['funding_rate'][0]['value'], 3)
        self.assertEqual(data['exchange_outflow'][0]['value'], 7)

    @patch('src.data_fetcher.os.getenv')
    def test_get_all_metrics_no_api_key(self, mock_getenv):
        """Test that it returns an empty dict if no API key is found."""
        mock_getenv.return_value = None
        data = get_all_metrics(slug="bitcoin")
        self.assertEqual(data, {})

if __name__ == '__main__':
    unittest.main()
