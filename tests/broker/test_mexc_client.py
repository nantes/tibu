import unittest
from unittest.mock import patch, MagicMock
import time
import hmac
import hashlib
from src.broker.mexc_client import MexcBroker

class TestMexcClientSignature(unittest.TestCase):

    def setUp(self):
        """Set up a new broker instance for each test."""
        self.key = 'test_key'
        self.secret = 'test_secret'
        with patch.dict('os.environ', {'MEXC_API_KEY': self.key, 'MEXC_API_SECRET': self.secret}):
            self.broker = MexcBroker()

    @patch('requests.get')
    def test_get_account_info_signature(self, mock_get):
        """Test the signature generation for the _get_account_info endpoint."""
        # Arrange
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'balances': []}
        mock_get.return_value = mock_response

        # Mock time to have a predictable timestamp
        with patch('time.time', return_value=1644489390.087):
            # Act
            self.broker._get_account_info()

            # Assert
            self.assertTrue(mock_get.called)
            kwargs = mock_get.call_args.kwargs
            sent_params = kwargs['params']
            signature = sent_params.pop('signature')

            # Manually create the expected signature
            # String to sign should be recvWindow=5000&timestamp=1644489390087
            expected_query_string = "recvWindow=5000&timestamp=1644489390087"
            expected_signature = hmac.new(self.secret.encode('utf-8'), expected_query_string.encode('utf-8'), hashlib.sha256).hexdigest()

            self.assertEqual(kwargs['headers']['X-MEXC-APIKEY'], self.key)
            self.assertEqual(sent_params['timestamp'], 1644489390087)
            self.assertEqual(sent_params['recvWindow'], 5000)
            self.assertEqual(signature, expected_signature)

    @patch('requests.post')
    def test_place_order_signature(self, mock_post):
        """Test the signature generation for the place_order endpoint."""
        # Arrange
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'orderId': '123'}
        mock_post.return_value = mock_response

        # Mock time for a predictable timestamp
        with patch('time.time', return_value=1644489390.087):
            # Act
            self.broker.place_order(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=0.1)

            # Assert
            self.assertTrue(mock_post.called)
            kwargs = mock_post.call_args.kwargs
            sent_params = kwargs['params']
            signature = sent_params.pop('signature')

            # Manually create the expected signature by sorting the params
            # Note: The real implementation sorts the keys of the params dict
            expected_query_string = "quantity=0.1&side=BUY&symbol=BTCUSDT&timestamp=1644489390087&type=MARKET"
            expected_signature = hmac.new(self.secret.encode('utf-8'), expected_query_string.encode('utf-8'), hashlib.sha256).hexdigest()

            self.assertEqual(signature, expected_signature)

class TestMexcClientOther(unittest.TestCase):

    def setUp(self):
        """Set up a new broker instance for each test."""
        with patch.dict('os.environ', {'MEXC_API_KEY': 'test_key', 'MEXC_API_SECRET': 'test_secret'}):
            self.broker = MexcBroker()

    @patch.dict('os.environ', {'MEXC_API_KEY': '', 'MEXC_API_SECRET': ''})
    def test_init_no_credentials_raises_error(self):
        """Test that the broker raises a ValueError if credentials are not set."""
        with self.assertRaises(ValueError) as context:
            MexcBroker()
        self.assertIn("Las credenciales de la API de MEXC deben estar configuradas", str(context.exception))

    @patch('src.broker.mexc_client.MexcBroker._get_account_info')
    def test_get_usdt_balance(self, mock_get_account_info):
        """Test the parsing of USDT balance from the account info response."""
        # Case 1: Successful retrieval
        mock_get_account_info.return_value = {
            'balances': [
                {'asset': 'BTC', 'free': '0.1', 'locked': '0.0'},
                {'asset': 'USDT', 'free': '1234.56', 'locked': '100.0'},
            ]
        }
        self.assertEqual(self.broker.get_usdt_balance(), 1234.56)

        # Case 2: API error
        mock_get_account_info.return_value = {"error": "API key is invalid."}
        self.assertEqual(self.broker.get_usdt_balance(), 0.0)

if __name__ == '__main__':
    unittest.main()
