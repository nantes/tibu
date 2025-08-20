import unittest
from unittest.mock import patch, MagicMock
from src.microstructure.data_fetcher import get_order_book_snapshot

class TestMicrostructureDataFetcher(unittest.TestCase):

    @patch('src.microstructure.data_fetcher.Client')
    def test_get_order_book_snapshot_success(self, MockClient):
        """Test successful fetching of an order book snapshot."""
        # 1. Setup the mock
        mock_api_instance = MagicMock()
        mock_order_book_response = {
            'lastUpdateId': 123456789,
            'bids': [
                ['9500.00', '10.0'],
                ['9499.00', '5.0']
            ],
            'asks': [
                ['9501.00', '8.0'],
                ['9502.00', '12.0']
            ]
        }
        mock_api_instance.get_order_book.return_value = mock_order_book_response
        MockClient.return_value = mock_api_instance

        # 2. Call the function
        order_book = get_order_book_snapshot(symbol='BTCUSDT')

        # 3. Assertions
        mock_api_instance.get_order_book.assert_called_once_with(symbol='BTCUSDT', limit=100)
        self.assertIn('bids', order_book)
        self.assertIn('asks', order_book)
        self.assertEqual(len(order_book['bids']), 2)
        self.assertEqual(order_book['asks'][0][0], '9501.00')

    @patch('src.microstructure.data_fetcher.Client')
    def test_get_order_book_snapshot_api_error(self, MockClient):
        """Test that an empty dict is returned on API exception."""
        # 1. Setup mock to raise an exception
        mock_api_instance = MagicMock()
        mock_api_instance.get_order_book.side_effect = Exception("API Error")
        MockClient.return_value = mock_api_instance

        # 2. Call the function
        order_book = get_order_book_snapshot(symbol='BTCUSDT')

        # 3. Assertions
        self.assertEqual(order_book, {})

if __name__ == '__main__':
    unittest.main()
