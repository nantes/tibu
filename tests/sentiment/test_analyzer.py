import unittest
from unittest.mock import patch, MagicMock
import time
from collections import deque

from src.sentiment.analyzer import SentimentAnalyzer

class TestNexusSentimentAnalyzer(unittest.TestCase):

    def setUp(self):
        """Set up a fresh analyzer for each test."""
        # Mock ConfigManager to avoid dependency on the actual config file
        self.mock_config_patch = patch('src.sentiment.analyzer.ConfigManager')
        self.MockConfigManager = self.mock_config_patch.start()

        # Mock the importlib.import_module call
        self.mock_import_module_patch = patch('importlib.import_module')
        self.mock_import_module = self.mock_import_module_patch.start()

        self.mock_news_fetcher = MagicMock()
        self.mock_import_module.return_value = self.mock_news_fetcher

        # Configure the mock to return specific sources
        mock_config_instance = self.MockConfigManager.return_value
        mock_config_instance.get_sentiment_config.return_value = {
            "sources": ["newsapi"],
            "newsapi": {"query": "test"}
        }

    def tearDown(self):
        """Stop the patchers."""
        self.mock_config_patch.stop()
        self.mock_import_module_patch.stop()

    def test_no_panic_when_activity_is_low_and_stable(self):
        """Test that the analyzer returns 'NORMAL' when keyword counts are low."""
        # Arrange
        self.mock_news_fetcher.get_texts.return_value = ["this is a normal news headline"]
        analyzer = SentimentAnalyzer()

        # Act & Assert
        for _ in range(20):
            result = analyzer.analyze(asset_slug="test")
            self.assertEqual(result['status'], 'NORMAL')

    def test_panic_detected_on_sudden_spike_from_baseline(self):
        """Test that a >200% increase from a baseline triggers a panic signal."""
        # Arrange
        analyzer = SentimentAnalyzer()
        current_time = time.time()

        # Establish a baseline: 1 mention per minute for 10 minutes
        analyzer.panic_history = deque([
            (current_time - 60 * i, 1) for i in range(11, 21)
        ])

        # Mock the fetcher to return a sudden spike of panic words
        self.mock_news_fetcher.get_texts.return_value = ["hack insolvency ban"] * 2 # 6 keywords

        # Act
        with patch('time.time', return_value=current_time):
            result = analyzer.analyze(asset_slug="test")

        # Assert
        self.assertEqual(result['status'], 'NORMAL') # 6 is not a >200% increase from 10

        # Now, mock a much larger spike that should trigger the panic
        self.mock_news_fetcher.get_texts.return_value = ["hack insolvency ban"] * 11 # 33 keywords

        with patch('time.time', return_value=current_time):
            result = analyzer.analyze(asset_slug="test")

        # previous_window_count is 10, recent_window_count is 33. Increase is 230%.
        self.assertEqual(result['status'], 'EXTREME_VOLATILITY_WARNING')


    def test_panic_detected_on_sudden_spike_from_zero(self):
        """Test that a significant number of keywords from a zero baseline triggers a panic."""
        # Arrange
        analyzer = SentimentAnalyzer()
        analyzer.panic_history.clear() # Ensure no history

        # Mock the fetcher to return a significant number of panic words
        self.mock_news_fetcher.get_texts.return_value = ["hack", "ban", "sec", "insolvency", "depeg", "war"] # 6 keywords

        # Act
        result = analyzer.analyze(asset_slug="test")

        # Assert
        self.assertEqual(result['status'], 'EXTREME_VOLATILITY_WARNING')

    def test_no_panic_if_increase_is_below_threshold(self):
        """Test that an increase below 200% does not trigger a panic signal."""
        # Arrange
        analyzer = SentimentAnalyzer()
        current_time = time.time()

        # Establish a baseline: 10 mentions in the previous 10 minutes
        analyzer.panic_history = deque([
            (current_time - 60 * i, 1) for i in range(11, 21)
        ])

        # Mock a smaller spike: 15 mentions in the recent 10 minutes
        self.mock_news_fetcher.get_texts.return_value = ["hack ban"] * 7 + ["hack"] # 15 keywords

        # Act
        with patch('time.time', return_value=current_time):
            result = analyzer.analyze(asset_slug="test")

        # Assert
        # previous_window_count = 10, recent_window_count = 15. Increase is 50%.
        self.assertEqual(result['status'], 'NORMAL')

if __name__ == '__main__':
    unittest.main()
