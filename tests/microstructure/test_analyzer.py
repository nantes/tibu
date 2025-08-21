import unittest
from src.microstructure.analyzer import analyze_spread, get_microstructure_signal

class TestMicrostructureAnalyzer(unittest.TestCase):

    def test_analyze_spread_success(self):
        """Test the spread analysis logic with valid Kraken ticker data."""
        # Represents a 0.05% spread
        sample_ticker_data = {
            "a": ["1000.05", "1", "1.000"],
            "b": ["1000.00", "1", "1.000"],
        }
        metrics = analyze_spread(sample_ticker_data)
        self.assertIn('spread_percent', metrics)
        self.assertAlmostEqual(metrics['spread_percent'], 0.00499775, places=5)

    def test_analyze_spread_invalid_data(self):
        """Test spread analysis with various forms of invalid or missing data."""
        self.assertEqual(analyze_spread({}), {})
        self.assertEqual(analyze_spread({"a": ["100.0"]}), {}) # Missing 'b'
        self.assertEqual(analyze_spread({"b": ["100.0"]}), {}) # Missing 'a'
        self.assertEqual(analyze_spread({"a": [], "b": []}), {}) # Empty lists

    def test_get_microstructure_signal(self):
        """Test the signal generation based on spread percentage."""
        # Test BUY signal (tight spread < 0.1%)
        buy_metrics = {'spread_percent': 0.05}
        self.assertEqual(get_microstructure_signal(buy_metrics), 1)

        # Test SELL signal (wide spread > 1.0%)
        sell_metrics = {'spread_percent': 1.5}
        self.assertEqual(get_microstructure_signal(sell_metrics), -1)

        # Test NEUTRAL signal (normal spread)
        neutral_metrics = {'spread_percent': 0.5}
        self.assertEqual(get_microstructure_signal(neutral_metrics), 0)

        # Test NEUTRAL signal (missing data)
        neutral_metrics_missing = {}
        self.assertEqual(get_microstructure_signal(neutral_metrics_missing), 0)

if __name__ == '__main__':
    unittest.main()
