import unittest
from unittest.mock import patch, MagicMock
from urllib.parse import parse_qs, urlparse
import hmac
import hashlib
from src.broker.mexc_client import MexcBroker

class TestMexcClient(unittest.TestCase):

    def setUp(self):
        """Set up a new broker instance for each test, with patched environment variables."""
        self.patcher = patch.dict('os.environ', {
            'MEXC_API_KEY': 'test_key',
            'MEXC_API_SECRET': 'test_secret'
        })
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

        self.broker.place_order(symbol, side, order_type, quantity)

        mock_post.assert_called_once()
        called_url = mock_post.call_args[0][0]

        # Verify the signature logic for POST requests
        parsed_url = urlparse(called_url)
        query_params = parse_qs(parsed_url.query)

        self.assertIn('https://api.mexc.com/api/v3/order', called_url)
        self.assertEqual(query_params['symbol'][0], symbol)
        self.assertIn('timestamp', query_params)
        self.assertIn('signature', query_params)

        signature = query_params.pop('signature')[0]

        # Re-create the string that was signed
        string_to_sign = '&'.join([f"{k}={v[0]}" for k, v in query_params.items()])

        expected_signature = hmac.new('test_secret'.encode('utf-8'), string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()
        self.assertEqual(signature, expected_signature)

    @patch('requests.get')
    def test_get_account_info_constructs_correct_request(self, mock_get):
        """Test that _get_account_info uses the 'Judas Tooth' signature logic."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'balances': [{'asset': 'USDT', 'free': '1000.0'}]}
        mock_get.return_value = mock_response

        self.broker._get_account_info()

        mock_get.assert_called_once()
        called_url = mock_get.call_args[0][0]

        # Verify the "Judas Tooth" signature logic
        parsed_url = urlparse(called_url)
        query_params = parse_qs(parsed_url.query)

        self.assertIn('https://api.mexc.com/api/v3/account', called_url)
        self.assertIn('timestamp', query_params)
        self.assertNotIn('recvWindow', query_params)
        self.assertIn('signature', query_params)

        # Re-create the signature to verify it's correct
        string_to_sign = f"timestamp={query_params['timestamp'][0]}"

        expected_signature = hmac.new('test_secret'.encode('utf-8'), string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()
        self.assertEqual(query_params['signature'][0], expected_signature)

    @patch.dict('os.environ', {'MEXC_API_KEY': '', 'MEXC_SECRET_KEY': ''})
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

        self.broker.place_sl_tp_order('BTCUSDT', 'SELL', 0.001, 50000.0, 'STOP_LOSS_MARKET')

        mock_post.assert_called_once()
        called_url = mock_post.call_args[0][0]

        parsed_url = urlparse(called_url)
        query_params = parse_qs(parsed_url.query)

        self.assertIn('stopPrice', query_params)
        self.assertEqual(query_params['stopPrice'][0], '50000.0')

    @patch('src.broker.mexc_client.MexcBroker._get_account_info')
    def test_get_usdt_balance(self, mock_get_account_info):
        """Test the parsing of USDT balance from the account info response."""
        mock_get_account_info.return_value = {'balances': [{'asset': 'USDT', 'free': '1234.56'}]}
        self.assertEqual(self.broker.get_usdt_balance(), 1234.56)

        mock_get_account_info.return_value = {'balances': [{'asset': 'BTC', 'free': '0.1'}]}
        self.assertEqual(self.broker.get_usdt_balance(), 0.0)

        mock_get_account_info.return_value = {"error": "API key is invalid."}
        self.assertEqual(self.broker.get_usdt_balance(), 0.0)

    @patch('src.broker.mexc_client.MexcBroker._get_account_info')
    @patch('logging.Logger.critical')
    def test_get_usdt_balance_logs_critical_error(self, mock_log_critical, mock_get_account_info):
        """Test that a critical error is logged when the account info contains an error."""
        mock_get_account_info.return_value = {"error": "API key is invalid."}
        self.broker.get_usdt_balance()
        mock_log_critical.assert_called_once_with("FALLO CATASTRÓFICO AL OBTENER INFO DE LA CUENTA. LA MANDÍBULA ESTÁ ROTA.")
