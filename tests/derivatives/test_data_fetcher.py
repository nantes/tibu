import unittest
from unittest.mock import patch, Mock
from src.derivatives.data_fetcher import get_derivatives_data, KRAKEN_TICKER_URL, BYBIT_OI_URL

class TestDerivativesDataFetcher(unittest.TestCase):

    def mock_requests_get(self, mock_kraken_payload, mock_bybit_payload):
        """Helper to mock requests.get with different responses for different URLs."""
        def side_effect(url, params=None):
            if url == KRAKEN_TICKER_URL:
                mock_response = Mock()
                mock_response.json.return_value = mock_kraken_payload
                mock_response.raise_for_status = Mock()
                return mock_response
            elif url == BYBIT_OI_URL:
                mock_response = Mock()
                mock_response.json.return_value = mock_bybit_payload
                mock_response.raise_for_status = Mock()
                return mock_response
            # Fallback for any other unexpected URL
            return Mock(status_code=404)
        return side_effect

    @patch('requests.get')
    def test_get_derivatives_data_success(self, mock_get):
        """Test successful fetching from both Kraken and Bybit."""
        # 1. Prepare mock payloads
        mock_kraken = {
            "error": [],
            "result": {"XBTUSD": {"c": ["50000"], "o": "49000"}}
        }
        mock_bybit = {
            "retCode": 0, "retMsg": "OK",
            "result": {"list": [
                {"openInterest": "1000"},
                {"openInterest": "900"}
            ]}
        }

        # 2. Configure mock
        mock_get.side_effect = self.mock_requests_get(mock_kraken, mock_bybit)

        # 3. Call the function
        data = get_derivatives_data(kraken_pair='XBTUSD', bybit_symbol='BTCUSDT')

        # 4. Assertions
        self.assertEqual(mock_get.call_count, 2)
        self.assertIn('last_trade_price', data)
        self.assertEqual(data['last_trade_price'], 50000.0)
        self.assertIn('latest_open_interest', data)
        self.assertEqual(data['latest_open_interest'], 1000.0)
        self.assertEqual(data['previous_open_interest'], 900.0)

    @patch('requests.get')
    def test_get_derivatives_data_kraken_fails(self, mock_get):
        """Test that data is still returned if only the Kraken call fails."""
        mock_kraken = {"error": ["EGeneral:Internal error"]}
        mock_bybit = {
            "retCode": 0, "retMsg": "OK",
            "result": {"list": [{"openInterest": "1000"}, {"openInterest": "900"}]}
        }
        mock_get.side_effect = self.mock_requests_get(mock_kraken, mock_bybit)

        data = get_derivatives_data(kraken_pair='XBTUSD', bybit_symbol='BTCUSDT')

        self.assertNotIn('last_trade_price', data) # Price info should be missing
        self.assertIn('latest_open_interest', data) # OI info should be present

    @patch('requests.get')
    def test_get_derivatives_data_bybit_fails(self, mock_get):
        """Test that data is still returned if only the Bybit call fails."""
        mock_kraken = {
            "error": [], "result": {"XBTUSD": {"c": ["50000"], "o": "49000"}}
        }
        mock_bybit = {"retCode": 10001, "retMsg": "Error"}
        mock_get.side_effect = self.mock_requests_get(mock_kraken, mock_bybit)

        data = get_derivatives_data(kraken_pair='XBTUSD', bybit_symbol='BTCUSDT')

        self.assertIn('last_trade_price', data) # Price info should be present
        self.assertNotIn('latest_open_interest', data) # OI info should be missing

if __name__ == '__main__':
    unittest.main()
