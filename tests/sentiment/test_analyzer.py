import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import sys
# Ensure modules are loaded
import src.database.manager as db_manager
import src.sentiment.analyzer as sent_analyzer
from src.sentiment.analyzer import SentimentAnalyzer

class TestModularSentimentAnalyzer(unittest.TestCase):

    def setUp(self):
        """Set up mocks for ConfigManager and importlib for each test."""
        # Patch ConfigManager where it is USED
        self.config_patcher = patch('src.sentiment.analyzer.ConfigManager')
        self.importlib_patcher = patch('src.sentiment.analyzer.importlib.import_module')

        # Patch sqlite3 connect in the database manager module object directly
        self.sqlite_connect_patcher = patch.object(db_manager.sqlite3, 'connect')

        # Patch pandas read_sql_query in the database manager module object directly
        # We need to find where 'pd' points to in db_manager
        self.pd_read_sql_patcher = patch.object(db_manager.pd, 'read_sql_query')

        self.MockConfigManager = self.config_patcher.start()
        self.mock_import_module = self.importlib_patcher.start()
        self.mock_connect = self.sqlite_connect_patcher.start()
        self.mock_read_sql = self.pd_read_sql_patcher.start()

        # Setup mocks
        self.mock_read_sql.return_value = pd.DataFrame(columns=['sentiment_santiment', 'sentiment_vader'])

        # Configure mock connection context manager
        self.mock_conn = MagicMock()
        self.mock_connect.return_value.__enter__.return_value = self.mock_conn

    def tearDown(self):
        self.config_patcher.stop()
        self.importlib_patcher.stop()
        self.sqlite_connect_patcher.stop()
        self.pd_read_sql_patcher.stop()

    def test_dynamic_fetcher_success(self):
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

    def test_llm_sentiment_integration(self):
        # Arrange
        mock_config_instance = self.MockConfigManager.return_value
        mock_config_instance.get_sentiment_config.return_value = {
            "sources": ["newsapi"],
            "llm_sentiment_enabled": True,
            "fusion_weights": {"newsapi": 1.0},
            "newsapi": {"query": "{asset_name}"}
        }
        mock_config_instance.get_sentiment_fusion_weights.return_value = {"newsapi": 1.0}

        # Mock Fetcher
        mock_news_fetcher = MagicMock()
        mock_news_fetcher.get_sentiment_score.return_value = {'score': 0.5, 'headlines': ['News 1']}

        def import_side_effect(module_path):
            if 'newsapi' in module_path:
                return mock_news_fetcher
            return MagicMock()
        self.mock_import_module.side_effect = import_side_effect

        # Mock LLM Analyzer
        mock_llm_analyzer = MagicMock()
        mock_llm_analyzer.analyze_sentiment.return_value = {'score': 0.9}

        analyzer = SentimentAnalyzer(llm_analyzer=mock_llm_analyzer)

        # Act
        result = analyzer.get_fused_sentiment(asset_slug="bitcoin")

        # Assert
        # Should use LLM score (0.9) instead of fetcher score (0.5)
        self.assertEqual(result['fused_score'], 0.9)
        mock_llm_analyzer.analyze_sentiment.assert_called_once()

if __name__ == '__main__':
    unittest.main()
