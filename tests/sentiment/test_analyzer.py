import unittest
from src.sentiment.analyzer import analyze_sentiment, get_sentiment_signal

class TestSentimentAnalyzer(unittest.TestCase):

    def test_get_sentiment_signal(self):
        """Test the contrarian sentiment signal generation."""
        # Extreme Fear -> BUY
        self.assertEqual(get_sentiment_signal(-0.6), 'BUY')
        self.assertEqual(get_sentiment_signal(-0.5), 'BUY')

        # Extreme Greed -> SELL
        self.assertEqual(get_sentiment_signal(0.5), 'SELL')
        self.assertEqual(get_sentiment_signal(0.7), 'SELL')

        # Neutral zone
        self.assertEqual(get_sentiment_signal(0.2), 'NEUTRAL')
        self.assertEqual(get_sentiment_signal(-0.4), 'NEUTRAL')
        self.assertEqual(get_sentiment_signal(0.0), 'NEUTRAL')

    def test_positive_sentiment(self):
        """Test that a clearly positive text returns a positive score."""
        text = "Bitcoin is soaring to new all-time highs, incredible rally!"
        score = analyze_sentiment(text)
        self.assertIsInstance(score, float)
        self.assertGreater(score, 0.5) # Expect a strongly positive score

    def test_negative_sentiment(self):
        """Test that a clearly negative text returns a negative score."""
        text = "The market is crashing horribly, a disaster for investors."
        score = analyze_sentiment(text)
        self.assertIsInstance(score, float)
        self.assertLess(score, -0.5) # Expect a strongly negative score

    def test_neutral_sentiment(self):
        """Test that a neutral text returns a score around 0."""
        text = "The price of Ethereum is currently 3000 USD."
        score = analyze_sentiment(text)
        self.assertIsInstance(score, float)
        # VADER often gives exactly 0 for neutral statements, but we allow a small range
        self.assertAlmostEqual(score, 0, delta=0.1)

    def test_non_string_input(self):
        """Test that non-string input is handled gracefully."""
        score = analyze_sentiment(12345)
        self.assertEqual(score, 0.0)

        score = analyze_sentiment(None)
        self.assertEqual(score, 0.0)

if __name__ == '__main__':
    unittest.main()
