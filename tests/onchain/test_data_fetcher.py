import unittest
from unittest.mock import patch, Mock
from src.onchain.data_fetcher import get_exchange_netflow_data, CRYPTOQUANT_NETFLOW_URL

class TestOnchainDataFetcher(unittest.TestCase):

    @patch('requests.get')
    def test_get_exchange_netflow_data_success(self, mock_get):
        """Test successful fetching of netflow data."""
        mock_payload = {
            "result": "ok",
            "data": [
                {"t": "2025-08-19T00:00:00Z", "v": 150.12},
                {"t": "2025-08-20T00:00:00Z", "v": -5048.91}
            ]
        }
        mock_response = Mock()
        mock_response.json.return_value = mock_payload
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        data = get_exchange_netflow_data()

        mock_get.assert_called_once_with(CRYPTOQUANT_NETFLOW_URL, timeout=15)
        self.assertEqual(len(data), 2)
        self.assertEqual(data[1]['v'], -5048.91)

    @patch('requests.get')
    def test_get_exchange_netflow_data_api_error(self, mock_get):
        """Test that an empty list is returned on API error."""
        mock_payload = {"result": "error", "data": []}
        mock_response = Mock()
        mock_response.json.return_value = mock_payload
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        data = get_exchange_netflow_data()
        self.assertEqual(data, [])

if __name__ == '__main__':
    unittest.main()
