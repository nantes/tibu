import unittest
from unittest.mock import Mock
from src.microstructure.data_fetcher import get_ticker_data

class TestMicrostructureDataFetcher(unittest.TestCase):

    def test_get_ticker_data_success(self):
        """Test successful fetching of ticker data with a mock client."""
        # 1. Create mock client
        mock_client = Mock()

        # 2. Configure mock response
        mock_response = {
            'name': 'Bitcoin',
            'tickers': [{'base': 'BTC', 'target': 'USD', 'spread_percentage': 0.1}]
        }
        mock_client.get_coin_ticker_by_id.return_value = mock_response

        # 3. Call function with injected client
        ticker_data = get_ticker_data(coin_id='bitcoin', client=mock_client)

        # 4. Assertions
        mock_client.get_coin_ticker_by_id.assert_called_once_with(
            id='bitcoin', exchange_ids='binance,kraken,coinbase'
        )
        self.assertIn('tickers', ticker_data)
        self.assertEqual(len(ticker_data['tickers']), 1)

    def test_get_ticker_data_api_error(self):
        """Test that an empty dict is returned on API exception."""
        mock_client = Mock()
        mock_client.get_coin_ticker_by_id.side_effect = Exception("API Error")

        ticker_data = get_ticker_data(coin_id='bitcoin', client=mock_client)
        self.assertEqual(ticker_data, {})

if __name__ == '__main__':
    unittest.main()
