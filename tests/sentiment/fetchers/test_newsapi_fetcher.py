import unittest
from unittest.mock import patch, MagicMock
import os

from src.sentiment.fetchers.newsapi_fetcher import get_sentiment_score

class TestNewsApiFetcher(unittest.TestCase):

    @patch.dict('os.environ', {'NEWS_API_KEY': 'fake_key'})
    @patch('newsapi.newsapi_client.NewsApiClient.get_everything')
    def test_get_sentiment_score_success(self, mock_get_everything):
        """Test a successful fetch and VADER analysis of news headlines."""
        # Arrange
        mock_get_everything.return_value = {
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
        mock_get_everything.assert_called_once()

    @patch.dict('os.environ', {'NEWS_API_KEY': 'fake_key'})
    @patch('newsapi.newsapi_client.NewsApiClient.get_everything')
    def test_get_sentiment_score_no_articles(self, mock_get_everything):
        """Test that a neutral score of 0.0 is returned for no articles."""
        # Arrange
        mock_get_everything.return_value = {"articles": []}

        # Act
        result = get_sentiment_score(query="unobtanium")

        # Assert
        self.assertEqual(result['score'], 0.0)
        self.assertEqual(result['headlines'], [])

    @patch.dict('os.environ', {'NEWS_API_KEY': 'fake_key'})
    @patch('newsapi.NewsApiClient')
    def test_get_sentiment_score_api_error(self, MockNewsApiClient):
        """Test that None is returned on an API exception."""
        # Arrange
        MockNewsApiClient.side_effect = Exception("API is down")

        # Act
        score = get_sentiment_score(query="bitcoin")

        # Assert
        self.assertIsNone(score)

    def test_get_sentiment_score_no_api_key(self):
        """Test that None is returned if the NEWS_API_KEY is not set."""
        # Act
        score = get_sentiment_score(query="bitcoin")

        # Assert
        self.assertIsNone(score)

if __name__ == '__main__':
    unittest.main()
