import unittest
from unittest.mock import patch, MagicMock
import time
import hmac
import hashlib
from src.broker import mexc_client

class TestMexcClient(unittest.TestCase):

    @patch.dict('os.environ', {'MEXC_API_KEY': 'test_key', 'MEXC_API_SECRET': 'test_secret'})
    @patch('requests.post')
    def test_place_order_constructs_correct_request(self, mock_post):
        """
        Test that place_order builds and signs the request correctly.
        """
        # 1. Setup the mock response from the server
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'symbol': 'BTCUSDT', 'orderId': '12345'}
        mock_post.return_value = mock_response

        # 2. Call the function
        symbol = 'BTCUSDT'
        side = 'BUY'
        order_type = 'MARKET'
        quantity = 0.001

        mexc_client.place_order(symbol, side, order_type, quantity)

        # 3. Assertions
        self.assertTrue(mock_post.called)

        # Get the arguments passed to requests.post
        args, kwargs = mock_post.call_args

        # Check URL
        self.assertEqual(args[0], 'https://api.mexc.com/api/v3/order')

        # Check Headers
        self.assertEqual(kwargs['headers']['X-MEXC-APIKEY'], 'test_key')

        # Check and verify the signature
        sent_params = kwargs['params']
        self.assertEqual(sent_params['symbol'], symbol)
        self.assertEqual(sent_params['side'], side)
        self.assertEqual(sent_params['type'], order_type)
        self.assertEqual(sent_params['quantity'], quantity)

        # Re-create the signature to verify it was done correctly
        signature = sent_params.pop('signature')
        query_string = '&'.join([f"{key}={value}" for key, value in sent_params.items()])
        expected_signature = hmac.new('test_secret'.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()

        self.assertEqual(signature, expected_signature)

    @patch.dict('os.environ', {'MEXC_API_KEY': 'test_key', 'MEXC_API_SECRET': 'test_secret'})
    @patch('requests.get')
    def test_get_account_info_constructs_correct_request(self, mock_get):
        """Test that get_account_info builds and signs the request correctly."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'balances': [{'asset': 'USDT', 'free': '1000.0'}]
        }
        mock_get.return_value = mock_response

        response = mexc_client.get_account_info()

        self.assertTrue(mock_get.called)
        args, kwargs = mock_get.call_args
        self.assertEqual(args[0], 'https://api.mexc.com/api/v3/account')

        sent_params = kwargs['params']
        signature = sent_params.pop('signature')
        query_string = '&'.join([f"{key}={value}" for key, value in sent_params.items()])
        expected_signature = hmac.new('test_secret'.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()
        self.assertEqual(signature, expected_signature)

        self.assertIn('balances', response)
        self.assertEqual(response['balances'][0]['asset'], 'USDT')


    @patch.dict('os.environ', {'MEXC_API_KEY': '', 'MEXC_API_SECRET': ''})
    def test_place_order_no_credentials(self):
        """Test that the function returns an error if credentials are not set."""
        result = mexc_client.place_order('BTCUSDT', 'BUY', 'MARKET', 0.001)
        self.assertIn('error', result)
        self.assertEqual(result['error'], 'API credentials not set.')

    @patch.dict('os.environ', {'MEXC_API_KEY': 'test_key', 'MEXC_API_SECRET': 'test_secret'})
    @patch('requests.post')
    def test_place_sl_tp_order_constructs_correct_request(self, mock_post):
        """
        Test that place_sl_tp_order builds and signs the request correctly.
        """
        # 1. Setup the mock response from the server
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'symbol': 'BTCUSDT', 'orderId': '12345'}
        mock_post.return_value = mock_response

        # 2. Call the function
        symbol = 'BTCUSDT'
        side = 'SELL'
        quantity = 0.001
        stop_price = 50000.0
        order_type = 'STOP_LOSS_MARKET'

        mexc_client.place_sl_tp_order(symbol, side, quantity, stop_price, order_type)

        # 3. Assertions
        self.assertTrue(mock_post.called)

        # Get the arguments passed to requests.post
        args, kwargs = mock_post.call_args

        # Check that the new parameters are present
        sent_params = kwargs['params']
        self.assertEqual(sent_params['stopPrice'], stop_price)
        self.assertEqual(sent_params['type'], order_type)


if __name__ == '__main__':
    unittest.main()
