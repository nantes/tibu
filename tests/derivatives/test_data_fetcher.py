import unittest
from unittest.mock import Mock
import pandas as pd
from src.derivatives.data_fetcher import get_derivatives_data

class TestDerivativesDataFetcher(unittest.TestCase):

    def test_get_derivatives_data_success(self):
        """Test successful fetching and parsing of derivatives data with a mock client."""
        # 1. Create a mock client
        mock_client = Mock()

        # 2. Configure mock responses
        mock_oi_response = [
            {'symbol': 'BTCUSDT', 'sumOpenInterest': '10000', 'sumOpenInterestValue': '100000000', 'timestamp': 1672531200000},
            {'symbol': 'BTCUSDT', 'sumOpenInterest': '11000', 'sumOpenInterestValue': '110000000', 'timestamp': 1672534800000}
        ]
        mock_fr_response = [
            {'symbol': 'BTCUSDT', 'fundingTime': 1672531200000, 'fundingRate': '0.0001'},
            {'symbol': 'BTCUSDT', 'fundingTime': 1672552800000, 'fundingRate': '0.0002'}
        ]
        mock_client.get_open_interest_hist.return_value = mock_oi_response
        mock_client.funding_rate_history.return_value = mock_fr_response

        # 3. Call the function with the injected client
        data = get_derivatives_data(symbol='BTCUSDT', limit=2, client=mock_client)

        # 4. Assertions
        self.assertIn('open_interest', data)
        self.assertIn('funding_rate', data)
        self.assertEqual(len(data['open_interest']), 2)
        self.assertEqual(data['funding_rate'].iloc[1]['fundingRate'], 0.0002)
        mock_client.get_open_interest_hist.assert_called_once()
        mock_client.funding_rate_history.assert_called_once()

    def test_get_derivatives_data_api_error(self):
        """Test that an empty dict is returned on API exception."""
        mock_client = Mock()
        mock_client.get_open_interest_hist.side_effect = Exception("API Error")

        data = get_derivatives_data(symbol='BTCUSDT', client=mock_client)
        self.assertEqual(data, {})

if __name__ == '__main__':
    unittest.main()
