import unittest
from unittest.mock import patch, MagicMock
import pandas as pd

from src.sentiment.analyzer import SentimentAnalyzer

class TestModularSentimentAnalyzer(unittest.TestCase):

    def setUp(self):
        """Set up mocks for ConfigManager and importlib for each test."""
        self.config_patcher = patch('src.sentiment.analyzer.ConfigManager')
        self.importlib_patcher = patch('src.sentiment.analyzer.importlib.import_module')
        self.db_patcher = patch('src.sentiment.analyzer.get_historical_fused_sentiment')

        self.MockConfigManager = self.config_patcher.start()
        self.mock_import_module = self.importlib_patcher.start()
        self.mock_get_historical = self.db_patcher.start()

        self.mock_get_historical.return_value = pd.Series([], dtype=float)

    def tearDown(self):
        self.config_patcher.stop()
        self.importlib_patcher.stop()
        self.db_patcher.stop()

    def test_dynamic_fetcher_success(self):
        """Test that the analyzer dynamically calls configured sources and fuses scores."""
        # Arrange
        mock_config_instance = self.MockConfigManager.return_value
        mock_config_instance.get_sentiment_config.return_value = {
            "sources": ["newsapi", "stocktwits"],
            "frenzy_threshold": 2.5, "extreme_threshold": 0.5, "baseline_window": 200,
            "newsapi": {"query": "test"}, "stocktwits": {"limit": 10}
        }
        mock_config_instance.get_sentiment_fusion_weights.return_value = {"newsapi": 0.4, "stocktwits": 0.6}

        mock_news_fetcher = MagicMock()
        mock_news_fetcher.get_sentiment_score.return_value = 0.8
        mock_stocktwits_fetcher = MagicMock()
        mock_stocktwits_fetcher.get_sentiment_score.return_value = 0.5

        def import_side_effect(module_path):
            if 'newsapi' in module_path:
                return mock_news_fetcher
            if 'stocktwits' in module_path:
                return mock_stocktwits_fetcher
            return MagicMock()
        self.mock_import_module.side_effect = import_side_effect

        analyzer = SentimentAnalyzer()
        self.mock_import_module.reset_mock() # Reset after instantiation

        # Act
        result = analyzer.get_fused_sentiment(asset_slug="bitcoin", asset_cashtag="$BTC", stocktwits_symbol='BTC.X')

        # Assert
        expected_fused_score = (0.8 * 0.4) + (0.5 * 0.6)
        self.assertAlmostEqual(result['fused_score'], expected_fused_score)
        self.assertEqual(result['signal'], -1)
        self.assertEqual(self.mock_import_module.call_count, 2)
        mock_news_fetcher.get_sentiment_score.assert_called_once()
        mock_stocktwits_fetcher.get_sentiment_score.assert_called_once()

    def test_robustness_to_fetcher_failure(self):
        """Test that the analyzer ignores a failing source and uses the successful one."""
        # Arrange
        mock_config_instance = self.MockConfigManager.return_value
        mock_config_instance.get_sentiment_config.return_value = {
            "sources": ["newsapi", "stocktwits"],
            "frenzy_threshold": 2.5, "extreme_threshold": 0.5, "baseline_window": 200,
            "newsapi": {"query": "test"}, "stocktwits": {"limit": 10}
        }
        mock_config_instance.get_sentiment_fusion_weights.return_value = {"newsapi": 0.4, "stocktwits": 0.6}

        mock_news_fetcher = MagicMock()
        mock_news_fetcher.get_sentiment_score.return_value = None
        mock_stocktwits_fetcher = MagicMock()
        mock_stocktwits_fetcher.get_sentiment_score.return_value = 0.9

        self.mock_import_module.side_effect = lambda path: mock_news_fetcher if 'newsapi' in path else mock_stocktwits_fetcher

        analyzer = SentimentAnalyzer()
        self.mock_import_module.reset_mock()

        # Act
        result = analyzer.get_fused_sentiment(asset_slug="bitcoin", asset_cashtag="$BTC", stocktwits_symbol='BTC.X')

        # Assert
        expected_fused_score = (0.9 * 0.6) / 0.6
        self.assertAlmostEqual(result['fused_score'], expected_fused_score)
        self.assertEqual(result['signal'], -1)

    def test_no_sources_configured(self):
        """Test that the analyzer returns a neutral signal if no sources are configured."""
        # Arrange
        mock_config_instance = self.MockConfigManager.return_value
        mock_config_instance.get_sentiment_config.return_value = {"sources": []}
        analyzer = SentimentAnalyzer()

        # Act
        result = analyzer.get_fused_sentiment()

        # Assert
        self.assertEqual(result['fused_score'], 0.0)
        self.assertEqual(result['signal'], 0)
        self.assertFalse(result['frenzy_mode_active'])

if __name__ == '__main__':
    unittest.main()
