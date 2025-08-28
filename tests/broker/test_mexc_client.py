import unittest
from unittest.mock import patch, MagicMock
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

        self.broker.place_order(symbol, side, order_type, quantity)

        # 3. Assert the request was made correctly
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertIn('https://api.mexc.com/api/v3/order', args[0])
        self.assertEqual(kwargs['headers']['X-MEXC-APIKEY'], 'test_key')
        self.assertEqual(kwargs['params']['symbol'], symbol)
        self.assertEqual(kwargs['params']['side'], side)
        self.assertIn('signature', kwargs['params'])

    @patch('requests.get')
    def test_get_account_info_constructs_correct_request(self, mock_get):
        """Test that get_account_info builds and signs the request correctly."""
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
        self.assertIn('signature', kwargs['params'])
        self.assertEqual(response['balances'][0]['asset'], 'USDT')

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
        self.assertIn('/api/v3/order', args[0])
        self.assertEqual(kwargs['params']['type'], 'STOP_LOSS_MARKET')
        self.assertEqual(kwargs['params']['stopPrice'], stop_price)
        self.assertIn('signature', kwargs['params'])

if __name__ == '__main__':
    unittest.main()
