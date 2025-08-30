import unittest
import pandas as pd
from unittest.mock import patch, MagicMock
from collections import deque
from src.sentiment.analyzer import SentimentAnalyzer

class TestSentimentAnalyzer(unittest.TestCase):

    def setUp(self):
        """Set up a fresh SentimentAnalyzer instance for each test."""
        # Patch dependencies that are not the focus of the tests
        self.config_patcher = patch('src.sentiment.analyzer.ConfigManager')
        self.db_patcher = patch('src.sentiment.analyzer.get_historical_fused_sentiment')

        self.mock_config_manager = self.config_patcher.start()
        self.mock_get_historical = self.db_patcher.start()

        # Configure default mock behaviors
        mock_config_instance = self.mock_config_manager.return_value
        mock_config_instance.get_sentiment_baseline_window.return_value = 200
        mock_config_instance.config.get.return_value = 2.5 # frenzy_threshold
        self.mock_get_historical.return_value = pd.DataFrame() # Return empty DataFrame

        self.analyzer = SentimentAnalyzer()

    def tearDown(self):
        self.config_patcher.stop()
        self.db_patcher.stop()

    @patch('src.sentiment.analyzer.get_vader_sentiment_score')
    def test_weighted_average_calculation(self, mock_vader):
        """
        Test that the fused score is calculated correctly based on the 70/30 weights.
        """
        # Arrange: mock VADER to return different scores for tweets and news
        def vader_side_effect(text_list):
            if "tweet" in text_list[0]:
                return 0.8  # High score for Twitter
            elif "news" in text_list[0]:
                return 0.2  # Low score for News
            return 0.0

        mock_vader.side_effect = vader_side_effect

        # Act
        result = self.analyzer.analyze_sentiment(
            news_headlines=["news headline"],
            tweet_texts=["tweet text"]
        )

        # Assert: Check if the calculation is correct
        # (0.8 * 0.7) + (0.2 * 0.3) = 0.56 + 0.06 = 0.62
        self.assertAlmostEqual(result['fused_score'], 0.62)

    @patch('src.sentiment.analyzer.get_vader_sentiment_score')
    def test_frenzy_mode_activation(self, mock_vader):
        """
        Test that frenzy mode activates when the z-score exceeds the threshold.
        """
        # Arrange: Set a known baseline and a high sentiment score
        self.analyzer.mean = 0.1
        self.analyzer.std_dev = 0.1
        self.analyzer.frenzy_threshold = 2.5
        mock_vader.return_value = 0.8 # This will lead to a very high fused score

        # Act
        result = self.analyzer.analyze_sentiment(
            news_headlines=["news"],
            tweet_texts=["tweet"]
        )

        # Assert: z_score = (0.8 - 0.1) / 0.1 = 7.0, which is > 2.5
        self.assertTrue(result['frenzy_mode_active'])
        self.assertAlmostEqual(result['z_score'], 7.0)

    def test_empty_inputs_return_neutral(self):
        """
        Test that providing no news or tweets results in a neutral signal.
        """
        # Act
        result = self.analyzer.analyze_sentiment(
            news_headlines=[],
            tweet_texts=[]
        )

        # Assert
        self.assertEqual(result['fused_score'], 0.0)
        self.assertEqual(result['signal'], 0)
        self.assertFalse(result['frenzy_mode_active'])

if __name__ == '__main__':
    unittest.main()
