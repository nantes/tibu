import unittest
from unittest.mock import patch, MagicMock
from src.sentiment.twitter_fetcher import get_recent_tweets

class TestTwitterFetcher(unittest.TestCase):

    @patch('src.sentiment.twitter_fetcher.tweepy.Client')
    @patch('src.sentiment.twitter_fetcher.os.getenv')
    def test_get_recent_tweets_success(self, mock_getenv, mock_tweepy_client):
        """Test successful fetching of tweets."""
        # Setup mocks
        mock_getenv.return_value = "dummy_bearer_token"
        mock_client_instance = MagicMock()

        # Mock the response from the search_recent_tweets call
        mock_tweet1 = MagicMock()
        mock_tweet1.text = "I love $BTC"
        mock_tweet2 = MagicMock()
        mock_tweet2.text = "Bitcoin is going to the moon"
        mock_client_instance.search_recent_tweets.return_value = MagicMock(data=[mock_tweet1, mock_tweet2])

        mock_tweepy_client.return_value = mock_client_instance

        # Call function
        tweets = get_recent_tweets(query="$BTC")

        # Assertions
        mock_getenv.assert_called_once_with('TWITTER_BEARER_TOKEN')
        mock_tweepy_client.assert_called_once_with("dummy_bearer_token")
        mock_client_instance.search_recent_tweets.assert_called_once()
        self.assertEqual(len(tweets), 2)
        self.assertEqual(tweets[0], "I love $BTC")

    @patch('src.sentiment.twitter_fetcher.os.getenv')
    def test_get_recent_tweets_no_token(self, mock_getenv):
        """Test that it returns an empty list if no token is found."""
        mock_getenv.return_value = None
        tweets = get_recent_tweets(query="$BTC")
        self.assertEqual(tweets, [])

if __name__ == '__main__':
    unittest.main()
