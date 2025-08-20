import unittest
from src.microstructure.analyzer import analyze_spread, get_microstructure_signal

class TestMicrostructureAnalyzer(unittest.TestCase):

    def test_analyze_spread(self):
        """Test the spread analysis logic."""
        sample_ticker_data = {
            'tickers': [
                {'spread_percentage': 0.1},
                {'spread_percentage': 0.2},
                {'spread_percentage': 0.3}
            ]
        }
        metrics = analyze_spread(sample_ticker_data)
        self.assertIn('avg_spread_percent', metrics)
        self.assertAlmostEqual(metrics['avg_spread_percent'], 0.2)

    def test_get_microstructure_signal(self):
        """Test the signal generation based on spread."""
        # Test BUY signal (tight spread)
        buy_metrics = {'avg_spread_percent': 0.05}
        self.assertEqual(get_microstructure_signal(buy_metrics), 1)

        # Test SELL signal (wide spread)
        sell_metrics = {'avg_spread_percent': 1.5}
        self.assertEqual(get_microstructure_signal(sell_metrics), -1)

        # Test NEUTRAL signal (normal spread)
        neutral_metrics = {'avg_spread_percent': 0.5}
        self.assertEqual(get_microstructure_signal(neutral_metrics), 0)

if __name__ == '__main__':
    unittest.main()
