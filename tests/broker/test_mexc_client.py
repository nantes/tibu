import unittest
from unittest.mock import patch, MagicMock
import time
import hmac
import hashlib
from src.broker.mexc_client import MexcBroker

class TestMexcClient(unittest.TestCase):

    def setUp(self):
        """Set up a new broker instance for each test, with patched environment variables."""
        self.patcher = patch.dict('os.environ', {'MEXC_API_KEY': 'test_key', 'MEXC_API_SECRET': 'test_secret'})
        self.mock_environ = self.patcher.start()
        self.broker = MexcBroker()

    def tearDown(self):
        """Stop the patcher."""
        self.patcher.stop()

    @patch('requests.post')
    def test_place_order_constructs_correct_request(self, mock_post):
        """
        Test that place_order builds and signs the request correctly.
        """
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'symbol': 'BTCUSDT', 'orderId': '12345'}
        mock_post.return_value = mock_response

        symbol = 'BTCUSDT'
        side = 'BUY'
        order_type = 'MARKET'
        quantity = 0.001

        # Use the broker instance from setUp
        self.broker.place_order(symbol, side, order_type, quantity)

        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args

        # Check basic request details
        self.assertEqual(args[0], 'https://api.mexc.com/api/v3/order')
        self.assertEqual(kwargs['headers']['X-MEXC-APIKEY'], 'test_key')

        # Check payload and signature logic
        sent_params = kwargs['params']
        self.assertIn('signature', sent_params)
        self.assertEqual(sent_params['symbol'], symbol)
        self.assertEqual(sent_params['side'], side)
        self.assertEqual(sent_params['type'], order_type)
        self.assertEqual(sent_params['quantity'], quantity)
        self.assertIn('timestamp', sent_params)
        self.assertIn('recvWindow', sent_params)

        # Re-create the signature to verify it's correct
        signature = sent_params.pop('signature')

        # The signing logic sorts the parameters, so we must too
        sorted_params = sorted(sent_params.items())
        query_string = '&'.join([f"{key}={value}" for key, value in sorted_params])

        expected_signature = hmac.new('test_secret'.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()
        self.assertEqual(signature, expected_signature)

    @patch('requests.get')
    def test_get_account_info_constructs_correct_request(self, mock_get):
        """Test that _get_account_info builds and signs the request correctly."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'balances': [{'asset': 'USDT', 'free': '1000.0'}]
        }
        mock_get.return_value = mock_response

        response = self.broker._get_account_info()

        mock_get.assert_called_once()
        args, kwargs = mock_get.call_args
        self.assertIn('/api/v3/account', args[0])
        self.assertIn('timestamp', kwargs['params'])
        self.assertIn('recvWindow', kwargs['params'])
        self.assertIn('signature', kwargs['params'])
        self.assertEqual(response['balances'][0]['asset'], 'USDT')

    @patch.dict('os.environ', {'MEXC_API_KEY': '', 'MEXC_API_SECRET': ''})
    def test_init_no_credentials_raises_error(self):
        """Test that the broker raises a ValueError if credentials are not set."""
        with self.assertRaises(ValueError) as context:
            MexcBroker()
        self.assertIn("Las credenciales de la API de MEXC deben estar configuradas", str(context.exception))

    @patch('requests.post')
    def test_place_sl_tp_order_constructs_correct_request(self, mock_post):
        """
        Test that place_sl_tp_order builds and signs the request correctly.
        """
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'symbol': 'BTCUSDT', 'orderId': '12345'}
        mock_post.return_value = mock_response

        symbol = 'BTCUSDT'
        side = 'SELL'
        quantity = 0.001
        stop_price = 50000.0
        order_type = 'STOP_LOSS_MARKET'

        self.broker.place_sl_tp_order(symbol, side, quantity, stop_price, order_type)

        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        sent_params = kwargs['params']
        self.assertEqual(sent_params['stopPrice'], stop_price)
        self.assertEqual(sent_params['type'], order_type)
        self.assertIn('signature', sent_params)

    @patch('src.broker.mexc_client.MexcBroker._get_account_info')
    def test_get_usdt_balance(self, mock_get_account_info):
        """Test the parsing of USDT balance from the account info response."""
        # Case 1: Successful retrieval
        mock_get_account_info.return_value = {
            'balances': [
                {'asset': 'BTC', 'free': '0.1', 'locked': '0.0'},
                {'asset': 'USDT', 'free': '1234.56', 'locked': '100.0'},
                {'asset': 'ETH', 'free': '2.5', 'locked': '0.0'}
            ]
        }
        self.assertEqual(self.broker.get_usdt_balance(), 1234.56)

        # Case 2: USDT not in balances
        mock_get_account_info.return_value = {
            'balances': [
                {'asset': 'BTC', 'free': '0.1', 'locked': '0.0'}
            ]
        }
        self.assertEqual(self.broker.get_usdt_balance(), 0.0)

        # Case 3: API error
        mock_get_account_info.return_value = {"error": "API key is invalid."}
        self.assertEqual(self.broker.get_usdt_balance(), 0.0)

        # Case 4: Malformed response
        mock_get_account_info.return_value = {"data": "malformed"}
        self.assertEqual(self.broker.get_usdt_balance(), 0.0)

if __name__ == '__main__':
    unittest.main()
