import unittest
from unittest.mock import patch, MagicMock
from src.sentiment.news_fetcher import get_crypto_news

class TestNewsFetcher(unittest.TestCase):

    @patch('src.sentiment.news_fetcher.NewsApiClient')
    @patch('src.sentiment.news_fetcher.API_KEY', 'DUMMY_API_KEY')
    def test_get_crypto_news_success(self, MockNewsApiClient):
        """Test successful fetching and parsing of news headlines."""
        # 1. Setup the mock
        mock_api_instance = MagicMock()
        mock_news_response = {
            'status': 'ok',
            'totalResults': 2,
            'articles': [
                {'title': 'Bitcoin Hits New Record High!', 'description': '...'},
                {'title': 'Ethereum Plummets Amid Market Fears', 'description': '...'},
                {'title': None, 'description': 'Article with no title'}, # Edge case
            ]
        }
        mock_api_instance.get_everything.return_value = mock_news_response
        MockNewsApiClient.return_value = mock_api_instance

        # 2. Call the function
        headlines = get_crypto_news(query='crypto')

        # 3. Assertions
        mock_api_instance.get_everything.assert_called_once_with(
            q='crypto', language='en', sort_by='publishedAt', page_size=20
        )
        self.assertIsInstance(headlines, list)
        self.assertEqual(len(headlines), 2)
        self.assertEqual(headlines[0], 'Bitcoin Hits New Record High!')
        self.assertIn('Ethereum Plummets Amid Market Fears', headlines)

    @patch('src.sentiment.news_fetcher.API_KEY', None)
    def test_get_crypto_news_no_api_key(self):
        """Test that the function returns an empty list if API key is not set."""
        headlines = get_crypto_news()
        self.assertEqual(headlines, [])

    @patch('src.sentiment.news_fetcher.NewsApiClient')
    @patch('src.sentiment.news_fetcher.API_KEY', 'DUMMY_API_KEY')
    def test_get_crypto_news_api_error(self, MockNewsApiClient):
        """Test handling of an error status from the API."""
        # 1. Setup the mock for an error response
        mock_api_instance = MagicMock()
        mock_error_response = {'status': 'error', 'message': 'API key invalid.'}
        mock_api_instance.get_everything.return_value = mock_error_response
        MockNewsApiClient.return_value = mock_api_instance

        # 2. Call the function
        headlines = get_crypto_news()

        # 3. Assertions
        self.assertEqual(headlines, [])

if __name__ == '__main__':
    unittest.main()
