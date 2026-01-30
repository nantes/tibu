import unittest
from unittest.mock import patch, MagicMock
import requests
from src.data.whale_alert_fetcher import WhaleAlertFetcher

class TestWhaleAlertFetcher(unittest.TestCase):
    def setUp(self):
        self.api_key = "test_api_key"
        self.fetcher = WhaleAlertFetcher(api_key=self.api_key)

    @patch('src.data.whale_alert_fetcher.requests.get')
    def test_fetch_transactions_success(self, mock_get):
        # Setup mock response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "result": "success",
            "transactions": [
                {"id": "1", "amount_usd": 1000000},
                {"id": "2", "amount_usd": 2000000}
            ]
        }
        mock_get.return_value = mock_response

        # Execute
        transactions = self.fetcher.fetch_transactions("bitcoin", 500000, 1600000000)

        # Verify
        self.assertEqual(len(transactions), 2)
        self.assertEqual(transactions[0]["id"], "1")
        mock_get.assert_called_once()
        args, kwargs = mock_get.call_args
        self.assertEqual(kwargs['params']['currency'], 'bitcoin')
        self.assertEqual(kwargs['params']['api_key'], 'test_api_key')

    @patch('src.data.whale_alert_fetcher.requests.get')
    def test_fetch_transactions_api_failure(self, mock_get):
        # Setup mock failure response (logic error from API, e.g. bad key)
        mock_response = MagicMock()
        mock_response.status_code = 200 # API returns 200 even on some errors, but with result='error'
        mock_response.json.return_value = {
            "result": "error",
            "message": "Invalid API Key"
        }
        mock_get.return_value = mock_response

        # Execute
        transactions = self.fetcher.fetch_transactions("bitcoin", 500000, 1600000000)

        # Verify
        self.assertEqual(len(transactions), 0)

    @patch('src.data.whale_alert_fetcher.requests.get')
    def test_fetch_transactions_network_error_retry(self, mock_get):
        # Setup mock to raise exception then succeed
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"result": "success", "transactions": []}

        # Raise exception first time, then return response
        mock_get.side_effect = [requests.exceptions.RequestException("Timeout"), mock_response]

        # Execute
        transactions = self.fetcher.fetch_transactions("bitcoin", 500000, 1600000000)

        # Verify retries occurred
        self.assertEqual(mock_get.call_count, 2)
        self.assertEqual(transactions, [])

    def test_missing_api_key(self):
        # Initialize with no key and empty env
        with patch.dict('os.environ', {}, clear=True):
             fetcher = WhaleAlertFetcher()
             transactions = fetcher.fetch_transactions("bitcoin", 500000, 1600000000)
             self.assertEqual(transactions, [])

if __name__ == '__main__':
    unittest.main()
