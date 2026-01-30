import unittest
from unittest.mock import patch, MagicMock
import requests
import threading
from src.notification.telegram_bot import TelegramBot

class TestTelegramBot(unittest.TestCase):

    def setUp(self):
        self.token = "fake_token"
        self.chat_id = "fake_chat_id"

    def test_init_disabled(self):
        """Test initialization when explicitly disabled."""
        bot = TelegramBot(self.token, self.chat_id, enabled=False)
        self.assertFalse(bot.enabled)

    def test_init_missing_credentials(self):
        """Test initialization with missing credentials disables the bot."""
        bot = TelegramBot("", "", enabled=True)
        self.assertFalse(bot.enabled)

    def test_init_enabled(self):
        """Test valid initialization."""
        bot = TelegramBot(self.token, self.chat_id, enabled=True)
        self.assertTrue(bot.enabled)

    @patch('threading.Thread')
    def test_send_message_spawns_thread(self, mock_thread_cls):
        """Test that send_message spawns a daemon thread."""
        bot = TelegramBot(self.token, self.chat_id, enabled=True)
        mock_thread_instance = MagicMock()
        mock_thread_cls.return_value = mock_thread_instance

        result = bot.send_message("Async Hello")

        self.assertTrue(result)
        mock_thread_cls.assert_called_once()
        args, kwargs = mock_thread_cls.call_args
        self.assertEqual(kwargs['target'], bot._send_payload_safe)
        self.assertEqual(kwargs['args'], ("Async Hello",))
        self.assertTrue(kwargs['daemon'])
        mock_thread_instance.start.assert_called_once()

    @patch('requests.post')
    def test_send_payload_success(self, mock_post):
        """Test the internal payload sender success."""
        bot = TelegramBot(self.token, self.chat_id, enabled=True)

        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        # Call internal method directly to test logic
        bot._send_payload("Hello World")

        mock_post.assert_called()
        args, kwargs = mock_post.call_args
        self.assertIn(f"https://api.telegram.org/bot{self.token}/sendMessage", args[0])

    @patch('requests.post')
    def test_send_payload_safe_handles_exception(self, mock_post):
        """Test that the safe wrapper catches exceptions from the retry logic."""
        bot = TelegramBot(self.token, self.chat_id, enabled=True)
        # Force failure after retries
        mock_post.side_effect = requests.exceptions.RequestException("Fail")

        # Should NOT raise exception, just log error
        with self.assertLogs(level='ERROR') as cm:
            bot._send_payload_safe("Fail Message")

        self.assertTrue(any("Fallo definitivo" in o for o in cm.output))
        # Logic tries 1 + 3 retries = 4 calls
        self.assertEqual(mock_post.call_count, 4)

if __name__ == '__main__':
    unittest.main()
