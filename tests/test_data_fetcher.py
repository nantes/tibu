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
        # This mock response simulates the structure of the GraphQL response
        # where each metric is aliased to getMetric_<index>
        mock_execute_gql.return_value = {
            "getMetric_0": {"timeseriesData": [{"value": 1}]},
            "getMetric_1": {"timeseriesData": [{"value": 2}]},
            "getMetric_2": {"timeseriesData": [{"value": 3}]},
            "getMetric_3": {"timeseriesData": [{"value": 4}]},
            "getMetric_4": {"timeseriesData": [{"value": 5}]},
            "getMetric_5": {"timeseriesData": [{"value": 6}]},
            "getMetric_6": {"timeseriesData": [{"value": 7}]},
        }

        # 2. Call the function
        data = get_all_metrics(slug="bitcoin")

        # 3. Assertions
        self.assertTrue(mock_execute_gql.called)
        self.assertEqual(len(data), 7)
        self.assertEqual(data['ohlcv'][0]['value'], 1)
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
