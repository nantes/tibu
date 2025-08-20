import unittest
from unittest.mock import Mock
from src.derivatives.data_fetcher import get_market_data

class TestDerivativesDataFetcher(unittest.TestCase):

    def test_get_market_data_success(self):
        """Test successful fetching of market data with a mock client."""
        # 1. Create a mock client
        mock_client = Mock()

        # 2. Configure mock response
        mock_response = [{'id': 'bitcoin', 'total_volume': 50000}]
        mock_client.get_coins_markets.return_value = mock_response

        # 3. Call the function with the injected client
        data = get_market_data(coin_id='bitcoin', vs_currency='usd', client=mock_client)

        # 4. Assertions
        mock_client.get_coins_markets.assert_called_once_with(
            vs_currency='usd', ids='bitcoin'
        )
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['id'], 'bitcoin')

    def test_get_market_data_api_error(self):
        """Test that an empty list is returned on API exception."""
        mock_client = Mock()
        mock_client.get_coins_markets.side_effect = Exception("API Error")

        data = get_market_data(coin_id='bitcoin', vs_currency='usd', client=mock_client)
        self.assertEqual(data, [])

if __name__ == '__main__':
    unittest.main()
