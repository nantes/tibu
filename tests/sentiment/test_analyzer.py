import unittest
from src.sentiment.analyzer import analyze_sentiment_data, get_sentiment_signal

class TestSentimentAnalyzer(unittest.TestCase):

    def test_analyze_sentiment_data(self):
        """Test analysis with a mock Santiment data structure."""
        mock_data = {
            "sentiment_balance": [{'value': 0.6}],
            "social_volume": [{'value': 1234}]
        }
        metrics = analyze_sentiment_data(mock_data)
        self.assertEqual(metrics['sentiment_balance'], 0.6)
        self.assertEqual(metrics['social_volume'], 1234)

    def test_get_sentiment_signal(self):
        """Test the contrarian sentiment signal generation."""
        # Extreme Greed -> SELL
        self.assertEqual(get_sentiment_signal({'sentiment_balance': 0.6}), -1)

        # Extreme Fear -> BUY
        self.assertEqual(get_sentiment_signal({'sentiment_balance': -0.6}), 1)

        # Neutral
        self.assertEqual(get_sentiment_signal({'sentiment_balance': 0.2}), 0)

        # Missing data
        self.assertEqual(get_sentiment_signal({}), 0)

if __name__ == '__main__':
    unittest.main()
