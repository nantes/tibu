import unittest
from unittest.mock import Mock
from src.microstructure.data_fetcher import get_order_book_snapshot

class TestMicrostructureDataFetcher(unittest.TestCase):

    def test_get_order_book_snapshot_success(self):
        """Test successful fetching of an order book snapshot with a mock client."""
        # 1. Create mock client
        mock_client = Mock()

        # 2. Configure mock response
        mock_order_book_response = {
            'lastUpdateId': 123456789,
            'bids': [['9500.00', '10.0']],
            'asks': [['9501.00', '8.0']]
        }
        mock_client.get_order_book.return_value = mock_order_book_response

        # 3. Call function with injected client
        order_book = get_order_book_snapshot(symbol='BTCUSDT', client=mock_client)

        # 4. Assertions
        mock_client.get_order_book.assert_called_once_with(symbol='BTCUSDT', limit=100)
        self.assertIn('bids', order_book)
        self.assertEqual(len(order_book['bids']), 1)

    def test_get_order_book_snapshot_api_error(self):
        """Test that an empty dict is returned on API exception with a mock client."""
        mock_client = Mock()
        mock_client.get_order_book.side_effect = Exception("API Error")

        order_book = get_order_book_snapshot(symbol='BTCUSDT', client=mock_client)
        self.assertEqual(order_book, {})

if __name__ == '__main__':
    unittest.main()
