import unittest
import pandas as pd
from unittest.mock import patch, MagicMock

from src.signals.sentiment import SentimentAnalyzer

class TestSentimentFrenzyMode(unittest.TestCase):

    def setUp(self):
        """Set up a common mock for ConfigManager for all tests."""
        self.mock_config_manager = MagicMock()
        self.mock_config_manager.get_sentiment_fusion_weights.return_value = {'news': 0.3, 'twitter': 0.7}
        self.mock_config_manager.get_extreme_sentiment_threshold.return_value = 0.5
        self.mock_config_manager.get_sentiment_frenzy_threshold.return_value = 2.5
        self.mock_config_manager.get_sentiment_baseline_window.return_value = 200

    @patch('src.signals.sentiment.os.path.exists')
    @patch('src.signals.sentiment.get_historical_fused_sentiment')
    @patch('src.signals.sentiment.ConfigManager')
    def test_frenzy_mode_activation(self, mock_config, mock_get_historical, mock_exists):
        """
        Verify that frenzy mode activates when the fused score exceeds the std dev threshold.
        """
        # Arrange
        mock_exists.return_value = False  # Ensure load_state fails and recalculates
        mock_config.return_value = self.mock_config_manager

        # Historical data: mean=0, std=0.1. Length is 204 to be > window size of 200.
        historical_data = pd.Series([0.1, -0.1, 0.05, -0.05] * 51)
        mock_get_historical.return_value = historical_data

        analyzer = SentimentAnalyzer()

        # Act: This score should trigger frenzy mode. Fused score = (0.1 * 0.3) + (0.9 * 0.7) = 0.03 + 0.63 = 0.66
        # Deviation |0.66 - 0.0| = 0.66. Threshold = 2.5 * ~0.08 = 0.2. 0.66 > 0.2, so frenzy should be active.
        # Note: pandas std of the series is ~0.081
        result = analyzer.analyze_sentiment(news_score=0.1, twitter_score=0.9)

        # Assert
        self.assertTrue(result['frenzy_mode_active'])
        self.assertEqual(result['signal'], -1) # Extreme greed -> SELL

    @patch('src.signals.sentiment.os.path.exists')
    @patch('src.signals.sentiment.get_historical_fused_sentiment')
    @patch('src.signals.sentiment.ConfigManager')
    def test_frenzy_mode_deactivation(self, mock_config, mock_get_historical, mock_exists):
        """
        Verify that frenzy mode does not activate for normal sentiment scores.
        """
        # Arrange
        mock_exists.return_value = False
        mock_config.return_value = self.mock_config_manager
        historical_data = pd.Series([0.1, -0.1, 0.05, -0.05] * 51)
        mock_get_historical.return_value = historical_data

        analyzer = SentimentAnalyzer()

        # Act: This score is well within the normal range. Fused score = (0.1 * 0.3) + (0.1 * 0.7) = 0.03 + 0.07 = 0.1
        result = analyzer.analyze_sentiment(news_score=0.1, twitter_score=0.1)

        # Assert
        self.assertFalse(result['frenzy_mode_active'])
        self.assertEqual(result['signal'], 0) # Neutral score

    @patch('src.signals.sentiment.os.path.exists')
    @patch('src.signals.sentiment.get_historical_fused_sentiment')
    @patch('src.signals.sentiment.ConfigManager')
    def test_signal_generation_logic(self, mock_config, mock_get_historical, mock_exists):
        """
        Test the standard contrarian signal generation logic.
        """
        # Arrange
        mock_exists.return_value = False
        mock_config.return_value = self.mock_config_manager
        mock_get_historical.return_value = pd.Series([0.0] * 200) # No variance, no frenzy

        analyzer = SentimentAnalyzer()

        # Act & Assert
        # Extreme Greed -> SELL. Fused = (0.8 * 0.3) + (0.8 * 0.7) = 0.24 + 0.56 = 0.8 > 0.5
        result_sell = analyzer.analyze_sentiment(news_score=0.8, twitter_score=0.8)
        self.assertEqual(result_sell['signal'], -1)

        # Extreme Fear -> BUY. Fused = (-0.8 * 0.3) + (-0.8 * 0.7) = -0.24 - 0.56 = -0.8 < -0.5
        result_buy = analyzer.analyze_sentiment(news_score=-0.8, twitter_score=-0.8)
        self.assertEqual(result_buy['signal'], 1)

        # Neutral. Fused = (0.1 * 0.3) + (-0.1 * 0.7) = 0.03 - 0.07 = -0.04
        result_neutral = analyzer.analyze_sentiment(news_score=0.1, twitter_score=-0.1)
        self.assertEqual(result_neutral['signal'], 0)

    @patch('src.signals.sentiment.os.path.exists')
    @patch('src.signals.sentiment.get_historical_fused_sentiment')
    @patch('src.signals.sentiment.ConfigManager')
    def test_empty_historical_data_handling(self, mock_config, mock_get_historical, mock_exists):
        """
        Test that the analyzer handles empty historical data gracefully.
        """
        # Arrange
        mock_exists.return_value = False
        mock_config.return_value = self.mock_config_manager
        mock_get_historical.return_value = pd.Series([], dtype=float)

        analyzer = SentimentAnalyzer()

        # Assert initial state
        self.assertEqual(analyzer.baseline_mean, 0)
        self.assertEqual(analyzer.baseline_std, 0)

        # Act: Fused = (1.0 * 0.3) + (1.0 * 0.7) = 1.0 > 0.5
        result = analyzer.analyze_sentiment(news_score=1.0, twitter_score=1.0)

        # Assert
        self.assertFalse(result['frenzy_mode_active']) # Should not activate with 0 std dev
        self.assertEqual(result['signal'], -1) # Signal logic should still work

if __name__ == '__main__':
    unittest.main()
