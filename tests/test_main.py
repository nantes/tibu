import unittest
from unittest.mock import patch, MagicMock
from src.main import TiburonBot

class TestTiburonBotInitialization(unittest.TestCase):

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
    def test_successful_initialization(self, mock_discord, mock_telegram, mock_whale, mock_satellite, mock_echo, mock_sentiment, mock_db, mock_broker, mock_config_manager, mock_dotenv, mock_logger):
        """Test that TiburonBot initializes successfully."""
        # Arrange
        mock_config_instance = MagicMock()
        mock_config_instance.get_microstructure_config.return_value = {
            'std_dev_multiplier': 2.5,
            'proximity_percent': 0.05
        }
        mock_config_instance.get_target_slugs.return_value = ['bitcoin']
        # Add mock for get_whale_alert_config
        mock_config_instance.get_whale_alert_config.return_value = {
            'enabled': True,
            'min_value_usd': 500000,
            'fetch_interval_seconds': 3600
        }
        mock_config_instance.get_telegram_config.return_value = {
            'enabled': True,
            'bot_token': 'fake',
            'chat_id': 'fake'
        }
        mock_config_instance.get_discord_config.return_value = {
            'enabled': True,
            'webhook_url': 'fake'
        }
        mock_config_manager.return_value = mock_config_instance

        # Act & Assert: Should initialize without raising an exception
        try:
            bot = TiburonBot()
            self.assertIsInstance(bot, TiburonBot)
        except Exception as e:
            self.fail(f"TiburonBot raised an unexpected exception during initialization: {e}")

if __name__ == '__main__':
    unittest.main()
