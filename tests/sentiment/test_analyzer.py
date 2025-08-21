import unittest
import numpy as np
from src.sentiment.analyzer import get_blended_sentiment_score, get_sentiment_signal, _get_text_sentiment

class TestSentimentAnalyzer(unittest.TestCase):

    def test_get_blended_sentiment_score(self):
        """Test the blended sentiment score calculation."""
        news = ["Market shows slight gains"]
        tweets = ["$BTC is a disaster", "we are all going to be poor"]

        # Calculate the expected score programmatically to avoid brittle tests
        expected_news_score = _get_text_sentiment(news[0])
        expected_tweet_score = np.mean([_get_text_sentiment(t) for t in tweets])
        expected_blended = (expected_news_score * 0.3) + (expected_tweet_score * 0.7)

        blended_score = get_blended_sentiment_score(news, tweets)
        self.assertAlmostEqual(blended_score, expected_blended)

        # Test with no tweets
        expected_news_only = expected_news_score * 0.3
        self.assertAlmostEqual(get_blended_sentiment_score(news, []), expected_news_only)

        # Test with no news
        expected_tweets_only = expected_tweet_score * 0.7
        self.assertAlmostEqual(get_blended_sentiment_score([], tweets), expected_tweets_only)

    def test_get_sentiment_signal(self):
        """Test the contrarian sentiment signal generation from a blended score."""
        # Extreme Fear -> BUY
        self.assertEqual(get_sentiment_signal(-0.6), 1)
        self.assertEqual(get_sentiment_signal(-0.5), 1)

        # Extreme Greed -> SELL
        self.assertEqual(get_sentiment_signal(0.5), -1)
        self.assertEqual(get_sentiment_signal(0.7), -1)

        # Neutral zone
        self.assertEqual(get_sentiment_signal(0.2), 0)
        self.assertEqual(get_sentiment_signal(-0.4), 0)
        self.assertEqual(get_sentiment_signal(0.0), 0)

if __name__ == '__main__':
    unittest.main()
