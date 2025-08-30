import unittest
from unittest.mock import patch, MagicMock
<<<<<<< HEAD
import time
import hmac
import hashlib
=======
>>>>>>> master
from src.broker.mexc_client import MexcBroker

class TestMexcClient(unittest.TestCase):

    def setUp(self):
        """Set up a new broker instance for each test."""
        with patch.dict('os.environ', {'MEXC_API_KEY': 'test_key', 'MEXC_API_SECRET': 'test_secret'}):
            self.broker = MexcBroker()

    @patch('requests.post')
    def test_place_order_constructs_correct_request(self, mock_post):
        """
        Test that place_order builds and signs the request correctly.
        """
        broker = MexcBroker()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'symbol': 'BTCUSDT', 'orderId': '12345'}
        mock_post.return_value = mock_response

        symbol = 'BTCUSDT'
        side = 'BUY'
        order_type = 'MARKET'
        quantity = 0.001

<<<<<<< HEAD
        broker.place_order(symbol, side, order_type, quantity)

        self.assertTrue(mock_post.called)
        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], 'https://api.mexc.com/api/v3/order')
=======
        self.broker.place_order(symbol, side, order_type, quantity)

        # 3. Assert the request was made correctly
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertIn('https://api.mexc.com/api/v3/order', args[0])
>>>>>>> master
        self.assertEqual(kwargs['headers']['X-MEXC-APIKEY'], 'test_key')
        self.assertEqual(kwargs['params']['symbol'], symbol)
        self.assertEqual(kwargs['params']['side'], side)
        self.assertIn('signature', kwargs['params'])

<<<<<<< HEAD
        sent_params = kwargs['params']
        self.assertEqual(sent_params['symbol'], symbol)
        self.assertEqual(sent_params['side'], side)
        self.assertEqual(sent_params['type'], order_type)
        self.assertEqual(sent_params['quantity'], quantity)

        signature = sent_params.pop('signature')
        query_string = '&'.join([f"{key}={value}" for key, value in sent_params.items()])
        expected_signature = hmac.new('test_secret'.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()
        self.assertEqual(signature, expected_signature)

    @patch.dict('os.environ', {'MEXC_API_KEY': 'test_key', 'MEXC_API_SECRET': 'test_secret'})
=======
>>>>>>> master
    @patch('requests.get')
    def test_get_account_info_constructs_correct_request(self, mock_get):
        """Test that _get_account_info builds and signs the request correctly."""
        broker = MexcBroker()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'balances': [{'asset': 'USDT', 'free': '1000.0'}]
        }
        mock_get.return_value = mock_response

<<<<<<< HEAD
        response = broker._get_account_info()
=======
        response = self.broker._get_account_info()
>>>>>>> master

        mock_get.assert_called_once()
        args, kwargs = mock_get.call_args
        self.assertIn('/api/v3/account', args[0])
        self.assertIn('timestamp', kwargs['params'])
        self.assertIn('signature', kwargs['params'])
        self.assertEqual(response['balances'][0]['asset'], 'USDT')

<<<<<<< HEAD
    @patch.dict('os.environ', {'MEXC_API_KEY': '', 'MEXC_API_SECRET': ''})
    def test_init_no_credentials_raises_error(self):
        """Test that the broker raises a ValueError if credentials are not set."""
        with self.assertRaises(ValueError) as context:
            MexcBroker()
        self.assertIn("Las credenciales de la API de MEXC deben estar configuradas", str(context.exception))
=======
    @patch.object(MexcBroker, '_get_account_info')
    def test_get_usdt_balance(self, mock_get_account_info):
        """Test that get_usdt_balance correctly parses the account info."""
        mock_get_account_info.return_value = {
            'balances': [
                {'asset': 'BTC', 'free': '0.1'},
                {'asset': 'USDT', 'free': '1234.56'}
            ]
        }
        balance = self.broker.get_usdt_balance()
        self.assertEqual(balance, 1234.56)

    def test_place_order_no_credentials(self):
        """Test that the class raises an error if credentials are not set."""
        with patch.dict('os.environ', {'MEXC_API_KEY': '', 'MEXC_API_SECRET': ''}):
            with self.assertRaises(ValueError):
                MexcBroker()
>>>>>>> master

    @patch('requests.post')
    def test_place_sl_tp_order_constructs_correct_request(self, mock_post):
        """
        Test that place_sl_tp_order builds and signs the request correctly.
        """
<<<<<<< HEAD
        broker = MexcBroker()

=======
>>>>>>> master
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'symbol': 'BTCUSDT', 'orderId': '12345'}
        mock_post.return_value = mock_response

        symbol = 'BTCUSDT'
        side = 'SELL'
        quantity = 0.001
        stop_price = 50000.0
        order_type = 'STOP_LOSS_MARKET'

<<<<<<< HEAD
        broker.place_sl_tp_order(symbol, side, quantity, stop_price, order_type)

        self.assertTrue(mock_post.called)
        args, kwargs = mock_post.call_args
        sent_params = kwargs['params']
        self.assertEqual(sent_params['stopPrice'], stop_price)
        self.assertEqual(sent_params['type'], order_type)

    @patch.dict('os.environ', {'MEXC_API_KEY': 'test_key', 'MEXC_API_SECRET': 'test_secret'})
    @patch('src.broker.mexc_client.MexcBroker._get_account_info')
    def test_get_usdt_balance(self, mock_get_account_info):
        """Test the parsing of USDT balance from the account info response."""
        broker = MexcBroker()

        # Case 1: Successful retrieval
        mock_get_account_info.return_value = {
            'balances': [
                {'asset': 'BTC', 'free': '0.1', 'locked': '0.0'},
                {'asset': 'USDT', 'free': '1234.56', 'locked': '100.0'},
                {'asset': 'ETH', 'free': '2.5', 'locked': '0.0'}
            ]
        }
        self.assertEqual(broker.get_usdt_balance(), 1234.56)

        # Case 2: USDT not in balances
        mock_get_account_info.return_value = {
            'balances': [
                {'asset': 'BTC', 'free': '0.1', 'locked': '0.0'}
            ]
        }
        self.assertEqual(broker.get_usdt_balance(), 0.0)

        # Case 3: API error
        mock_get_account_info.return_value = {"error": "API key is invalid."}
        self.assertEqual(broker.get_usdt_balance(), 0.0)

        # Case 4: Malformed response
        mock_get_account_info.return_value = {"data": "malformed"}
        self.assertEqual(broker.get_usdt_balance(), 0.0)
=======
        self.broker.place_sl_tp_order(symbol, side, quantity, stop_price, order_type)

        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertIn('/api/v3/order', args[0])
        self.assertEqual(kwargs['params']['type'], 'STOP_LOSS_MARKET')
        self.assertEqual(kwargs['params']['stopPrice'], stop_price)
        self.assertIn('signature', kwargs['params'])
>>>>>>> master

if __name__ == '__main__':
    unittest.main()
