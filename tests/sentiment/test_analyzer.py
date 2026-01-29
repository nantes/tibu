import unittest
from unittest.mock import patch, MagicMock
import pandas as pd

class TestModularSentimentAnalyzer(unittest.TestCase):

    def setUp(self):
        """Set up mocks for ConfigManager and importlib for each test."""
        self.config_patcher = patch('src.config.manager.ConfigManager')
        self.importlib_patcher = patch('src.sentiment.analyzer.importlib.import_module')
        # We'll patch recalculate_baseline to avoid DB issues
        self.baseline_patcher = patch('src.sentiment.analyzer.SentimentAnalyzer.recalculate_baseline')

        self.MockConfigManager = self.config_patcher.start()
        self.mock_import_module = self.importlib_patcher.start()
        self.mock_baseline = self.baseline_patcher.start()

    def tearDown(self):
        self.config_patcher.stop()
        self.importlib_patcher.stop()
        self.baseline_patcher.stop()

    def test_dynamic_fetcher_success(self):
        from src.sentiment.analyzer import SentimentAnalyzer

        # Arrange
        mock_config_instance = self.MockConfigManager.return_value
        mock_config_instance.get_sentiment_config.return_value = {
            "sources": ["newsapi", "stocktwits"],
            "frenzy_threshold": 2.5, "extreme_threshold": 0.5, "baseline_window": 200,
            "newsapi": {"query": "{asset_name}"}, "stocktwits": {"limit": 10}
        }
        mock_config_instance.get_sentiment_fusion_weights.return_value = {"newsapi": 0.4, "stocktwits": 0.6}

        mock_news_fetcher = MagicMock()
        mock_news_fetcher.get_sentiment_score.return_value = {'score': 0.8, 'headlines': ['test']}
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

        # Act
        result = analyzer.get_fused_sentiment(asset_slug="bitcoin", asset_cashtag="$BTC", stocktwits_symbol='BTC.X')

        # Assert
        expected_fused_score = (0.8 * 0.4) + (0.5 * 0.6)
        self.assertAlmostEqual(result['fused_score'], expected_fused_score)
        self.assertEqual(result['signal'], -1)

    def test_robustness_to_fetcher_failure(self):
        from src.sentiment.analyzer import SentimentAnalyzer

        # Arrange
        mock_config_instance = self.MockConfigManager.return_value
        mock_config_instance.get_sentiment_config.return_value = {
            "sources": ["newsapi", "stocktwits"],
            "frenzy_threshold": 2.5, "extreme_threshold": 0.5, "baseline_window": 200,
            "newsapi": {"query": "{asset_name}"}, "stocktwits": {"limit": 10}
        }
        mock_config_instance.get_sentiment_fusion_weights.return_value = {"newsapi": 0.4, "stocktwits": 0.6}

        mock_news_fetcher = MagicMock()
        mock_news_fetcher.get_sentiment_score.return_value = None
        mock_stocktwits_fetcher = MagicMock()
        mock_stocktwits_fetcher.get_sentiment_score.return_value = 0.9

        def import_side_effect(module_path):
            if 'newsapi' in module_path:
                return mock_news_fetcher
            if 'stocktwits' in module_path:
                return mock_stocktwits_fetcher
            return MagicMock()
        self.mock_import_module.side_effect = import_side_effect

        analyzer = SentimentAnalyzer()

        # Act
        result = analyzer.get_fused_sentiment(asset_slug="bitcoin", asset_cashtag="$BTC", stocktwits_symbol='BTC.X')

        # Assert
        expected_fused_score = (0.9 * 0.6) / 0.6
        self.assertAlmostEqual(result['fused_score'], expected_fused_score)
        self.assertEqual(result['signal'], -1)

    def test_no_sources_configured(self):
        from src.sentiment.analyzer import SentimentAnalyzer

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
