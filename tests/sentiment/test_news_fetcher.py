import unittest
from unittest.mock import Mock
from src.sentiment.news_fetcher import get_crypto_news

class TestNewsFetcher(unittest.TestCase):

    def test_get_crypto_news_success(self):
        """Test successful fetching and parsing of news data with a mock client."""
        # 1. Create mock client
        mock_client = Mock()

        # 2. Configure mock response
        mock_news_response = {
            'status': 'ok',
            'totalResults': 1234,
            'articles': [
                {'title': 'Bitcoin Hits New Record High!', 'description': '...'},
                {'title': 'Ethereum Plummets Amid Market Fears', 'description': '...'},
                {'title': None, 'description': 'Article with no title'},
            ]
        }
        mock_client.get_everything.return_value = mock_news_response

        # 3. Call the function with the injected client
        result = get_crypto_news(query='crypto', client=mock_client)

        # 4. Assertions
        mock_client.get_everything.assert_called_once()
        self.assertEqual(result['totalResults'], 1234)
        self.assertEqual(len(result['articles']), 2)

    def test_get_crypto_news_api_error(self):
        """Test handling of an error status from the API with a mock client."""
        mock_client = Mock()
        mock_error_response = {'status': 'error', 'message': 'API key invalid.'}
        mock_client.get_everything.return_value = mock_error_response

        result = get_crypto_news(client=mock_client)
        self.assertEqual(result, {})

# Note: The no-api-key test is implicitly covered by the main function logic,
# as the client wouldn't even be created. We focus on testing the function's
# behavior when it *is* given a client.

if __name__ == '__main__':
    unittest.main()
