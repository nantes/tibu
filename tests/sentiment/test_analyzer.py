import unittest
from unittest.mock import patch, MagicMock
from src.sentiment.analyzer import analyze_sentiment_data
from src.signals.sentiment import get_sentiment_signal

# Mock config values for testing
MOCK_FUSION_WEIGHTS = {"santiment": 0.6, "vader": 0.4}
MOCK_EXTREME_THRESHOLD = 0.5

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

    def test_analyze_sentiment_data_missing(self):
        """Test robustness with missing or malformed data."""
        self.assertEqual(analyze_sentiment_data({})['sentiment_balance'], 0.0)
        self.assertEqual(analyze_sentiment_data({"sentiment_balance": []})['sentiment_balance'], 0.0)
        self.assertEqual(analyze_sentiment_data({"sentiment_balance": [{'value': None}]})['sentiment_balance'], 0.0)


    @patch('src.sentiment.analyzer.ConfigManager')
    def test_get_sentiment_signal_fusion(self, MockConfigManager):
        """Test the fused sentiment signal generation."""
        # Create a mock instance of the config manager
        mock_config_instance = MockConfigManager.return_value
        mock_config_instance.get_sentiment_fusion_weights.return_value = MOCK_FUSION_WEIGHTS
        mock_config_instance.get_extreme_sentiment_threshold.return_value = MOCK_EXTREME_THRESHOLD

        # --- Test Scenarios ---
        print("\nTesting Fused Sentiment Signals...")

        # 1. Strong Santiment Greed, Neutral VADER -> SELL
        # Fused Score = (0.9 * 0.6) + (0.1 * 0.4) = 0.54 + 0.04 = 0.58 > 0.5
        print("  Scenario 1: Strong Santiment Greed")
        self.assertEqual(get_sentiment_signal({'sentiment_balance': 0.9}, vader_score=0.1), -1)

        # 2. Strong Santiment Fear, Neutral VADER -> BUY
        # Fused Score = (-0.9 * 0.6) + (0.1 * 0.4) = -0.54 + 0.04 = -0.5 < -0.5
        print("  Scenario 2: Strong Santiment Fear")
        self.assertEqual(get_sentiment_signal({'sentiment_balance': -0.9}, vader_score=0.1), 1)

        # 3. Neutral Santiment, Strong VADER Greed -> SELL
        # Fused Score = (0.1 * 0.6) + (0.9 * 0.4) = 0.06 + 0.36 = 0.42 < 0.5 (NEUTRAL)
        # Let's adjust VADER to be stronger to trigger the signal
        # Fused Score = (0.1 * 0.6) + (1.0 * 0.4) = 0.06 + 0.4 = 0.46 < 0.5 (NEUTRAL)
        # The prompt used 0.4 for vader weight, which makes it hard to trigger. Let's assume a strong VADER score.
        # Fused Score = (0.2 * 0.6) + (1.0 * 0.4) = 0.12 + 0.4 = 0.52 > 0.5 -> SELL
        print("  Scenario 3: Strong VADER Greed")
        self.assertEqual(get_sentiment_signal({'sentiment_balance': 0.2}, vader_score=1.0), -1)

        # 4. Conflicting signals -> NEUTRAL
        # Fused Score = (0.8 * 0.6) + (-0.8 * 0.4) = 0.48 - 0.32 = 0.16
        print("  Scenario 4: Conflicting Signals")
        self.assertEqual(get_sentiment_signal({'sentiment_balance': 0.8}, vader_score=-0.8), 0)

        # 5. Both neutral -> NEUTRAL
        print("  Scenario 5: Both Neutral")
        self.assertEqual(get_sentiment_signal({'sentiment_balance': 0.1}, vader_score=0.1), 0)

        # 6. Missing Santiment data, only VADER -> NEUTRAL (based on VADER score)
        # Fused score = (0.0 * 0.6) + (0.8 * 0.4) = 0.32 < 0.5
        print("  Scenario 6: Missing Santiment")
        self.assertEqual(get_sentiment_signal({}, vader_score=0.8), 0)

if __name__ == '__main__':
    unittest.main()
