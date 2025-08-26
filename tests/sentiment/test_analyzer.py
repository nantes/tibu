import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
from src.signals.sentiment import SentimentAnalyzer

class TestSentimentAnalyzer(unittest.TestCase):

    @patch('src.signals.sentiment.ConfigManager')
    @patch('src.signals.sentiment.get_historical_fused_sentiment')
    def test_db_file_initialization_from_config(self, mock_get_historical, mock_config_manager):
        """
        Test that SentimentAnalyzer correctly initializes its db_file from the ConfigManager
        when no db_file is provided.
        """
        # Arrange: Configure the mock ConfigManager to return a specific path
        mock_instance = MagicMock()
        mock_instance.get_database_path.return_value = "path/from/config.db"
        mock_instance.get_sentiment_fusion_weights.return_value = {}
        mock_instance.get_extreme_sentiment_threshold.return_value = 0.5
        mock_instance.get_sentiment_frenzy_threshold.return_value = 3.0
        mock_instance.get_sentiment_baseline_window.return_value = 200
        mock_config_manager.return_value = mock_instance

        # Mock the database call to prevent errors during initialization
        mock_get_historical.return_value = pd.Series(dtype=float)

        # Act: Initialize SentimentAnalyzer without a db_file argument
        analyzer = SentimentAnalyzer()

        # Assert: Check that db_file was set from the config
        self.assertEqual(analyzer.db_file, "path/from/config.db")
        # Verify that the config manager's method was called
        mock_instance.get_database_path.assert_called_once()

    @patch('src.signals.sentiment.ConfigManager')
    @patch('src.signals.sentiment.get_historical_fused_sentiment')
    def test_db_file_initialization_with_argument(self, mock_get_historical, mock_config_manager):
        """
        Test that SentimentAnalyzer uses the provided db_file argument, preserving testability.
        """
        # Arrange: Configure the mock ConfigManager
        mock_instance = MagicMock()
        mock_instance.get_sentiment_fusion_weights.return_value = {}
        mock_instance.get_extreme_sentiment_threshold.return_value = 0.5
        mock_instance.get_sentiment_frenzy_threshold.return_value = 3.0
        mock_instance.get_sentiment_baseline_window.return_value = 200
        mock_config_manager.return_value = mock_instance

        # Mock the database call
        mock_get_historical.return_value = pd.Series(dtype=float)

        test_db_path = "test/specific_path.db"

        # Act: Initialize SentimentAnalyzer WITH a db_file argument
        analyzer = SentimentAnalyzer(db_file=test_db_path)

        # Assert: Check that the provided db_file was used
        self.assertEqual(analyzer.db_file, test_db_path)
        # Verify that the config manager's method was NOT called
        mock_instance.get_database_path.assert_not_called()

if __name__ == '__main__':
    unittest.main()
