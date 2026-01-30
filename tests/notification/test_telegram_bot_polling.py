import unittest
from unittest.mock import patch, MagicMock
import time
from src.notification.telegram_bot import TelegramBot

class TestTelegramBotPolling(unittest.TestCase):
    def setUp(self):
        self.bot = TelegramBot("token", "123456", enabled=True)

    @patch('requests.get')
    def test_poll_loop_receives_command(self, mock_get):
        # Mock response structure
        update_data = {
            "ok": True,
            "result": [
                {
                    "update_id": 1,
                    "message": {
                        "chat": {"id": 123456},
                        "text": "/status"
                    }
                }
            ]
        }

        # Setup mock to return data once, then stop polling
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = update_data

        def side_effect(*args, **kwargs):
            self.bot._polling_active = False # Stop after one call
            return mock_response

        mock_get.side_effect = side_effect

        # Handler mock
        handler = MagicMock()

        # Start polling (manually call loop to avoid threading issues in test)
        self.bot.command_handler = handler
        self.bot._polling_active = True
        self.bot._poll_loop()

        # Verify handler called
        handler.assert_called_with("/status", [], "123456")

    @patch('requests.get')
    def test_poll_loop_ignores_wrong_chat_id(self, mock_get):
        update_data = {
            "ok": True,
            "result": [
                {
                    "update_id": 2,
                    "message": {
                        "chat": {"id": 999999}, # Wrong ID
                        "text": "/stop"
                    }
                }
            ]
        }
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = update_data

        def side_effect(*args, **kwargs):
            self.bot._polling_active = False
            return mock_response

        mock_get.side_effect = side_effect

        handler = MagicMock()
        self.bot.command_handler = handler
        self.bot._polling_active = True
        self.bot._poll_loop()

        handler.assert_not_called()
