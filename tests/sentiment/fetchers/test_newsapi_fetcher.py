import unittest
from unittest.mock import patch, MagicMock
import os
import src.sentiment.fetchers.newsapi_fetcher as fetcher
from src.sentiment.fetchers.newsapi_fetcher import get_sentiment_score

class TestNewsApiFetcher(unittest.TestCase):

    def setUp(self):
        # Reset global cache state before each test
        fetcher._last_fetch_time = 0
        fetcher._cached_data = {"score": 0.0, "headlines": []}

    @patch.dict('os.environ', {'NEWS_API_KEY': 'fake_key'})
    @patch('src.sentiment.fetchers.newsapi_fetcher.NewsApiClient')
    def test_get_sentiment_score_success(self, MockNewsApiClient):
        """Test a successful fetch and VADER analysis of news headlines."""
        # Arrange
        mock_instance = MockNewsApiClient.return_value
        mock_instance.get_everything.return_value = {
            "articles": [
                {"title": "Bitcoin soars to new heights!"}, # Positive
                {"title": "Crypto market crashes horribly."}  # Negative
            ]
        }

        # Act
        score = get_sentiment_score(query="bitcoin")

        # Assert
        self.assertIsNotNone(score)
        self.assertIsInstance(score, dict)
        self.assertIsInstance(score['score'], float)
        self.assertEqual(len(score['headlines']), 2)
        mock_instance.get_everything.assert_called_once()

    @patch.dict('os.environ', {'NEWS_API_KEY': 'fake_key'})
    @patch('src.sentiment.fetchers.newsapi_fetcher.NewsApiClient')
    def test_get_sentiment_score_no_articles(self, MockNewsApiClient):
        """Test that a neutral score of 0.0 is returned for no articles."""
        # Arrange
        mock_instance = MockNewsApiClient.return_value
        mock_instance.get_everything.return_value = {"articles": []}

        # Act
        result = get_sentiment_score(query="unobtanium")

        # Assert
        self.assertEqual(result['score'], 0.0)
        self.assertEqual(result['headlines'], [])

    @patch.dict('os.environ', {'NEWS_API_KEY': 'fake_key'})
    @patch('src.sentiment.fetchers.newsapi_fetcher.NewsApiClient')
    def test_get_sentiment_score_api_error(self, MockNewsApiClient):
        """Test that None is returned on an API exception."""
        # Arrange
        mock_instance = MockNewsApiClient.return_value
        mock_instance.get_everything.side_effect = Exception("API is down")

        # Act
        result = get_sentiment_score(query="bitcoin")
        
        # Assert
        self.assertIsNone(result)

    def test_get_sentiment_score_no_api_key(self):
        """Test that None is returned if the NEWS_API_KEY is not set."""
        # Act
        with patch.dict('os.environ', {}, clear=True):
            score = get_sentiment_score(query="bitcoin")

        # Assert
        self.assertIsNone(score)

if __name__ == '__main__':
    unittest.main()