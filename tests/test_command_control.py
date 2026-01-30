import unittest
from unittest.mock import patch, MagicMock
from src.main import TiburonBot
import time

class TestCommandControl(unittest.TestCase):
    @patch('src.main.setup_logger')
    @patch('src.main.load_dotenv')
    @patch('src.main.ConfigManager')
    @patch('src.main.MexcBroker')
    @patch('src.main.initialize_database')
    @patch('src.main.SentimentAnalyzer')
    @patch('src.main.EchoAnalyzer')
    @patch('src.main.SatelliteAnalyzer')
    @patch('src.main.WhaleAlertAnalyzer')
    @patch('src.main.TelegramBot')
    @patch('src.main.DiscordBot')
    def setUp(self, mock_discord, mock_telegram, mock_whale, mock_satellite, mock_echo, mock_sentiment, mock_db, mock_broker, mock_config_manager, mock_dotenv, mock_logger):

        # Setup ConfigManager mock to allow successful init
        mock_config_instance = MagicMock()
        mock_config_instance.get_microstructure_config.return_value = {}
        mock_config_instance.get_target_slugs.return_value = ['bitcoin']
        mock_config_instance.get_whale_alert_config.return_value = {}
        mock_config_instance.get_telegram_config.return_value = {'enabled': True, 'bot_token': 'fake', 'chat_id': 'fake'}
        mock_config_instance.get_discord_config.return_value = {'enabled': False}
        mock_config_instance.get_llm_config.return_value = {'enabled': False}
        mock_config_instance.get_config_value.return_value = {}

        mock_config_manager.return_value = mock_config_instance

        # Init bot
        self.bot = TiburonBot()

        # Ensure telegram_bot is a mock we can inspect
        self.bot.telegram_bot = MagicMock()

    def test_status_command(self):
        self.bot._handle_telegram_command("/status", [], "123")
        self.bot.telegram_bot.send_message.assert_called()
        args = self.bot.telegram_bot.send_message.call_args[0][0]
        self.assertIn("TIBURÓN STATUS", args)

    def test_stop_command(self):
        self.assertFalse(self.bot.shutdown_event.is_set())
        self.bot._handle_telegram_command("/stop", [], "123")
        self.assertTrue(self.bot.shutdown_event.is_set())
        self.assertTrue(self.bot.wake_event.is_set())
        self.bot.telegram_bot.send_message.assert_called_with("🛑 Stopping TIBURÓN-01...")

    def test_force_command(self):
        old_ts = self.bot.next_full_cycle_timestamp
        # Move time forward slightly to ensure change
        time.sleep(0.01)

        self.bot._handle_telegram_command("/force", [], "123")

        # Timestamp should be updated to approx now (greater than old init time)
        self.assertGreaterEqual(self.bot.next_full_cycle_timestamp, old_ts)
        self.assertTrue(self.bot.wake_event.is_set())
        self.bot.telegram_bot.send_message.assert_called_with("⚡ Forcing analysis cycle...")

    def test_ping_command(self):
        self.bot._handle_telegram_command("/ping", [], "123")
        self.bot.telegram_bot.send_message.assert_called_with("Pong 🏓")
