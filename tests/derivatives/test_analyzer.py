import unittest
from src.derivatives.analyzer import analyze_derivatives_data
from src.signals.derivatives import get_derivatives_signal

class TestDerivativesAnalyzer(unittest.TestCase):

    def setUp(self):
        """Set up common base data for tests."""
        # A stable series of historical funding rates
        self.base_funding_rates = [{'value': v} for v in [0.0001, 0.0001, 0.0001, 0.0001, 0.0001, 0.0001, 0.0001, 0.0001, 0.0001, 0.0001]]
        # For these rates, mean is 0.0001 and std dev is 0. A more realistic series would have some variance.
        # Let's use a slightly more varied series:
        self.base_funding_rates = [{'value': v} for v in [0.0001, 0.00011, 0.00009, 0.0001, 0.00012, 0.00008, 0.0001, 0.00011, 0.00009, 0.0001]]
        # mean=0.0001, std=approx 9.8e-6. 2*std = 1.96e-5.
        # Upper threshold = 0.0001 + 0.0000196 = 0.0001196
        # Lower threshold = 0.0001 - 0.0000196 = 0.0000804

    def test_long_squeeze_scenario(self):
        """Test for a long squeeze: Price UP, OI UP, Funding Extremely POSITIVE."""
        mock_data = {
            "ohlcv": [{'open': 100, 'close': 105}],
            "open_interest": [{'value': 900}, {'value': 1000}],
            # Add an extremely positive funding rate at the end
            "funding_rate": self.base_funding_rates + [{'value': 0.00013}] # This is > upper threshold
        }
        # The analyzer needs at least 2 ohlcv points
        mock_data["ohlcv"].insert(0, {'open': 95, 'close': 100})

        metrics = analyze_derivatives_data(mock_data)
        self.assertTrue(metrics['price_increased'])
        self.assertTrue(metrics['oi_increased'])
        self.assertTrue(metrics['funding_rate_positive'])
        self.assertFalse(metrics['funding_rate_negative'])

        # Verify the final signal
        self.assertEqual(get_derivatives_signal(metrics), -1, "Should signal SHORT for long squeeze")

    def test_short_squeeze_scenario(self):
        """Test for a short squeeze: Price DOWN, OI UP, Funding Extremely NEGATIVE."""
        mock_data = {
            "ohlcv": [{'open': 100, 'close': 95}],
            "open_interest": [{'value': 900}, {'value': 1000}],
            # Add an extremely negative funding rate at the end
            "funding_rate": self.base_funding_rates + [{'value': 0.00007}] # This is < lower threshold
        }
        mock_data["ohlcv"].insert(0, {'open': 105, 'close': 100})

        metrics = analyze_derivatives_data(mock_data)
        self.assertTrue(metrics['price_decreased'])
        self.assertTrue(metrics['oi_increased'])
        self.assertFalse(metrics['funding_rate_positive'])
        self.assertTrue(metrics['funding_rate_negative'])

        # Verify the final signal
        self.assertEqual(get_derivatives_signal(metrics), 1, "Should signal LONG for short squeeze")

    def test_neutral_funding_scenario(self):
        """Test for a neutral signal when funding is not extreme."""
        mock_data = {
            "ohlcv": [{'open': 100, 'close': 105}],
            "open_interest": [{'value': 900}, {'value': 1000}],
            # Add a normal funding rate at the end
            "funding_rate": self.base_funding_rates + [{'value': 0.00011}] # This is within thresholds
        }
        mock_data["ohlcv"].insert(0, {'open': 95, 'close': 100})

        metrics = analyze_derivatives_data(mock_data)
        self.assertTrue(metrics['price_increased'])
        self.assertTrue(metrics['oi_increased'])
        # The key assertion: funding is NOT considered extreme
        self.assertFalse(metrics['funding_rate_positive'])
        self.assertFalse(metrics['funding_rate_negative'])

        # Verify the final signal
        self.assertEqual(get_derivatives_signal(metrics), 0, "Should signal NEUTRAL when funding is not extreme")

    def test_insufficient_data_scenario(self):
        """Test that the analyzer handles insufficient data gracefully."""
        # Not enough funding rate data
        mock_data = {
            "ohlcv": [{'open': 100, 'close': 105}],
            "open_interest": [{'value': 900}, {'value': 1000}],
            "funding_rate": [{'value': 0.0001}] * 5 # Only 5 data points
        }
        mock_data["ohlcv"].insert(0, {'open': 95, 'close': 100})

        metrics = analyze_derivatives_data(mock_data)
        # All funding metrics should be None because no analysis was performed
        self.assertIsNone(metrics['funding_rate_positive'])
        self.assertIsNone(metrics['funding_rate_negative'])

        # The final signal should be neutral
        self.assertEqual(get_derivatives_signal(metrics), 0, "Should be NEUTRAL with incomplete metrics")


if __name__ == '__main__':
    unittest.main()
