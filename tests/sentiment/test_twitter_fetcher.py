import unittest
from unittest.mock import patch, MagicMock
import time

from src.sentiment.twitter_fetcher import TwitterFetcher

class TestTwitterFetcher(unittest.TestCase):

    @patch.dict('os.environ', {'TWITTER_BEARER_TOKEN': 'fake_token'})
    @patch('tweepy.Client')
    def test_fetches_from_api_on_first_call_with_correct_query(self, mock_tweepy_client):
        """Test that the API is called on the first fetch with the correct query."""
        # Arrange
        mock_api = mock_tweepy_client.return_value
        mock_api.search_recent_tweets.return_value = MagicMock(data=[MagicMock(text="Tweet 1")])
        fetcher = TwitterFetcher()
        asset_slug = "bitcoin"

        # Act
        tweets = fetcher.fetch_tweets_for_asset(asset_slug)

        # Assert
        expected_query = f'"{asset_slug}" crypto lang:en -is:retweet'
        mock_api.search_recent_tweets.assert_called_once_with(query=expected_query, max_results=100)
        self.assertEqual(len(tweets), 1)
        self.assertEqual(tweets[0], "Tweet 1")

    @patch.dict('os.environ', {'TWITTER_BEARER_TOKEN': 'fake_token'})
    @patch('tweepy.Client')
    def test_returns_cached_result_within_duration(self, mock_tweepy_client):
        """Test that the API is not called again if the cache is fresh."""
        # Arrange
        mock_api = mock_tweepy_client.return_value
        mock_api.search_recent_tweets.return_value = MagicMock(data=[MagicMock(text="Fresh Tweet")])
        fetcher = TwitterFetcher()
        asset_slug = "bitcoin"

        # Act
        first_call_tweets = fetcher.fetch_tweets_for_asset(asset_slug)
        second_call_tweets = fetcher.fetch_tweets_for_asset(asset_slug)

        # Assert
        mock_api.search_recent_tweets.assert_called_once()
        self.assertEqual(first_call_tweets, second_call_tweets)
        self.assertEqual(second_call_tweets[0], "Fresh Tweet")

    @patch.dict('os.environ', {'TWITTER_BEARER_TOKEN': 'fake_token'})
    @patch('time.time')
    @patch('tweepy.Client')
    def test_fetches_new_results_after_duration(self, mock_tweepy_client, mock_time):
        """Test that the API is called again after the cache expires."""
        # Arrange
        mock_api = mock_tweepy_client.return_value
        first_response = MagicMock(data=[MagicMock(text="First Call Tweet")])
        second_response = MagicMock(data=[MagicMock(text="Second Call Tweet")])
        mock_api.search_recent_tweets.side_effect = [first_response, second_response]

        cache_duration = 10
        fetcher = TwitterFetcher(cache_duration_seconds=cache_duration)
        asset_slug = "bitcoin"

        initial_time = 1000000.0
        mock_time.return_value = initial_time

        # Act
        first_call_tweets = fetcher.fetch_tweets_for_asset(asset_slug)

        mock_time.return_value = initial_time + cache_duration + 5

        second_call_tweets = fetcher.fetch_tweets_for_asset(asset_slug)

        # Assert
        self.assertEqual(mock_api.search_recent_tweets.call_count, 2)
        self.assertEqual(first_call_tweets[0], "First Call Tweet")
        self.assertEqual(second_call_tweets[0], "Second Call Tweet")

    @patch.dict('os.environ', {'TWITTER_BEARER_TOKEN': 'fake_token'})
    @patch('time.time')
    @patch('tweepy.Client')
    def test_returns_stale_cache_on_api_error(self, mock_tweepy_client, mock_time):
        """Test that stale cache is returned if the API fails after a successful fetch."""
        # Arrange
        mock_api = mock_tweepy_client.return_value
        first_response = MagicMock(data=[MagicMock(text="Good Tweet")])
        mock_api.search_recent_tweets.side_effect = [first_response, Exception("API is down")]

        cache_duration = 10
        fetcher = TwitterFetcher(cache_duration_seconds=cache_duration)
        asset_slug = "bitcoin"

        initial_time = 1000000.0
        mock_time.return_value = initial_time

        # Act
        good_tweets = fetcher.fetch_tweets_for_asset(asset_slug)

        mock_time.return_value = initial_time + cache_duration + 5

        stale_tweets = fetcher.fetch_tweets_for_asset(asset_slug)

        # Assert
        self.assertEqual(mock_api.search_recent_tweets.call_count, 2)
        self.assertEqual(good_tweets, stale_tweets)
        self.assertEqual(stale_tweets[0], "Good Tweet")

if __name__ == '__main__':
    unittest.main()
