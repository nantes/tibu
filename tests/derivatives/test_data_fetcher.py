import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
from src.derivatives.data_fetcher import get_derivatives_data

class TestDerivativesDataFetcher(unittest.TestCase):

    @patch('src.derivatives.data_fetcher.Client')
    def test_get_derivatives_data_success(self, MockClient):
        """Test successful fetching and parsing of derivatives data."""
        # 1. Setup the mock
        mock_api_instance = MagicMock()

        # Mock response for open interest
        mock_oi_response = [
            {'symbol': 'BTCUSDT', 'sumOpenInterest': '10000', 'sumOpenInterestValue': '100000000', 'timestamp': 1672531200000},
            {'symbol': 'BTCUSDT', 'sumOpenInterest': '11000', 'sumOpenInterestValue': '110000000', 'timestamp': 1672534800000}
        ]

        # Mock response for funding rate
        mock_fr_response = [
            {'symbol': 'BTCUSDT', 'fundingTime': 1672531200000, 'fundingRate': '0.0001'},
            {'symbol': 'BTCUSDT', 'fundingTime': 1672552800000, 'fundingRate': '0.0002'}
        ]

        mock_api_instance.get_open_interest_hist.return_value = mock_oi_response
        mock_api_instance.funding_rate_history.return_value = mock_fr_response
        MockClient.return_value = mock_api_instance

        # 2. Call the function
        data = get_derivatives_data(symbol='BTCUSDT', limit=2)

        # 3. Assertions
        self.assertIn('open_interest', data)
        self.assertIn('funding_rate', data)
        self.assertIsInstance(data['open_interest'], pd.DataFrame)
        self.assertIsInstance(data['funding_rate'], pd.DataFrame)

        # Check open interest data
        self.assertEqual(len(data['open_interest']), 2)
        self.assertEqual(data['open_interest'].iloc[0]['sumOpenInterest'], 10000)

        # Check funding rate data
        self.assertEqual(len(data['funding_rate']), 2)
        self.assertEqual(data['funding_rate'].iloc[1]['fundingRate'], 0.0002)

    @patch('src.derivatives.data_fetcher.Client')
    def test_get_derivatives_data_api_error(self, MockClient):
        """Test that an empty dict is returned on API exception."""
        # 1. Setup mock to raise an exception
        mock_api_instance = MagicMock()
        mock_api_instance.get_open_interest_hist.side_effect = Exception("API Error")
        MockClient.return_value = mock_api_instance

        # 2. Call the function
        data = get_derivatives_data(symbol='BTCUSDT')

        # 3. Assertions
        self.assertEqual(data, {})

if __name__ == '__main__':
    unittest.main()
