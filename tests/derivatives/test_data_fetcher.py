import unittest
from unittest.mock import patch, Mock
from src.derivatives.data_fetcher import get_derivatives_data, KRAKEN_TICKER_URL, BYBIT_OI_URL, BYBIT_FUNDING_URL

class TestDerivativesDataFetcher(unittest.TestCase):

    def mock_requests_get(self, mock_kraken, mock_bybit_oi, mock_bybit_funding):
        """Helper to mock requests.get for all three API calls."""
        def side_effect(url, params=None):
            if url == KRAKEN_TICKER_URL:
                mock_response = Mock()
                mock_response.json.return_value = mock_kraken
                mock_response.raise_for_status = Mock()
                return mock_response
            elif url == BYBIT_OI_URL:
                mock_response = Mock()
                mock_response.json.return_value = mock_bybit_oi
                mock_response.raise_for_status = Mock()
                return mock_response
            elif url == BYBIT_FUNDING_URL:
                mock_response = Mock()
                mock_response.json.return_value = mock_bybit_funding
                mock_response.raise_for_status = Mock()
                return mock_response
            return Mock(status_code=404)
        return side_effect

    @patch('requests.get')
    def test_get_derivatives_data_success(self, mock_get):
        """Test successful fetching from all three sources."""
        mock_kraken = {"error": [], "result": {"XBTUSD": {"c": ["50000"], "o": "49000"}}}
        mock_bybit_oi = {
            "retCode": 0, "result": {"list": [{"openInterest": "1000"}, {"openInterest": "900"}]}
        }
        mock_bybit_funding = {
            "retCode": 0, "result": {"list": [{"fundingRate": "0.01"}]}
        }

        mock_get.side_effect = self.mock_requests_get(mock_kraken, mock_bybit_oi, mock_bybit_funding)

        data = get_derivatives_data(kraken_pair='XBTUSD', bybit_symbol='BTCUSDT')

        self.assertEqual(mock_get.call_count, 3)
        self.assertIn('last_trade_price', data)
        self.assertIn('latest_open_interest', data)
        self.assertIn('funding_rate', data)
        self.assertEqual(data['funding_rate'], 0.01)

    @patch('requests.get')
    def test_get_derivatives_data_one_source_fails(self, mock_get):
        """Test that data is still returned if one of the three sources fails."""
        mock_kraken = {"error": [], "result": {"XBTUSD": {"c": ["50000"], "o": "49000"}}}
        mock_bybit_oi = {"retCode": 10001, "retMsg": "OI Error"} # This one will fail
        mock_bybit_funding = {
            "retCode": 0, "result": {"list": [{"fundingRate": "0.01"}]}
        }

        mock_get.side_effect = self.mock_requests_get(mock_kraken, mock_bybit_oi, mock_bybit_funding)

        data = get_derivatives_data(kraken_pair='XBTUSD', bybit_symbol='BTCUSDT')

        self.assertIn('last_trade_price', data)
        self.assertNotIn('latest_open_interest', data) # OI should be missing
        self.assertIn('funding_rate', data)

if __name__ == '__main__':
    unittest.main()
