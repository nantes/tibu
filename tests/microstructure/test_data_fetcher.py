import unittest
from unittest.mock import patch, Mock
from src.microstructure.data_fetcher import get_order_book_data, KRAKEN_ORDER_BOOK_URL

class TestMicrostructureDataFetcher(unittest.TestCase):

    @patch('requests.get')
    def test_get_order_book_data_success(self, mock_get):
        """Test successful fetching of order book data."""
        mock_payload = {
            "error": [],
            "result": {
                "XXBTZUSD": {
                    "asks": [["50001.0", "1.0", 123]],
                    "bids": [["49999.0", "2.0", 456]]
                }
            }
        }
        mock_response = Mock()
        mock_response.json.return_value = mock_payload
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        data = get_order_book_data(pair='XBTUSD', count=1)

        mock_get.assert_called_once_with(KRAKEN_ORDER_BOOK_URL, params={'pair': 'XBTUSD', 'count': 1})
        self.assertIn('asks', data)
        self.assertEqual(len(data['asks']), 1)
        self.assertEqual(data['bids'][0][0], "49999.0")

    @patch('requests.get')
    def test_get_order_book_data_api_error(self, mock_get):
        """Test that an empty dict is returned on API error."""
        mock_payload = {"error": ["EGeneral:Invalid arguments"]}
        mock_response = Mock()
        mock_response.json.return_value = mock_payload
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        data = get_order_book_data(pair='XBTUSD')
        self.assertEqual(data, {})

if __name__ == '__main__':
    unittest.main()
