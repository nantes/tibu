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
    def test_successful_initialization(self, mock_echo, mock_sentiment, mock_db, mock_broker, mock_config_manager, mock_dotenv, mock_logger):
        """Test that TiburonBot initializes successfully when all configurations are correct."""
        # Arrange: Mock the ConfigManager to return a valid Coinglass API key
        mock_config_instance = MagicMock()
        mock_config_instance.get_coinglass_api_key.return_value = "valid_coinglass_key"
        mock_config_manager.return_value = mock_config_instance

        # Act & Assert: Should initialize without raising an exception
        try:
            bot = TiburonBot()
            self.assertIsInstance(bot, TiburonBot)
        except ValueError:
            self.fail("TiburonBot raised ValueError unexpectedly during initialization.")

    @patch('src.main.setup_logger')
    @patch('src.main.load_dotenv')
    @patch('src.main.ConfigManager')
    @patch('src.main.MexcBroker')
    @patch('src.main.initialize_database')
    @patch('src.main.SentimentAnalyzer')
    @patch('src.main.EchoAnalyzer')
    def test_initialization_fails_without_coinglass_key(self, mock_echo, mock_sentiment, mock_db, mock_broker, mock_config_manager, mock_dotenv, mock_logger):
        """Test that TiburonBot raises a ValueError if the Coinglass API key is missing."""
        # Arrange: Mock the ConfigManager to return None for the Coinglass API key
        mock_config_instance = MagicMock()
        mock_config_instance.get_coinglass_api_key.return_value = None
        mock_config_manager.return_value = mock_config_instance

        # Act & Assert: Should raise a ValueError
        with self.assertRaises(ValueError) as context:
            TiburonBot()

        self.assertIn("Missing critical configuration: COINGLASS_API_KEY", str(context.exception))

if __name__ == '__main__':
    unittest.main()
