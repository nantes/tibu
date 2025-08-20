import unittest
from src.derivatives.analyzer import analyze_market_data, get_market_data_signal

class TestDerivativesAnalyzer(unittest.TestCase):

    def setUp(self):
        """Set up sample data for testing."""
        self.sample_market_data = [{
            'id': 'bitcoin',
            'price_change_percentage_24h': 6.5,
            'total_volume': 50000000000
        }]

    def test_analyze_market_data(self):
        """Test the extraction of metrics from market data."""
        metrics = analyze_market_data(self.sample_market_data)
        self.assertIn('price_change_24h_percent', metrics)
        self.assertEqual(metrics['price_change_24h_percent'], 6.5)

    def test_get_market_data_signal(self):
        """Test the signal generation from market data metrics."""
        # Test BUY signal (strong positive price change)
        buy_metrics = {'price_change_24h_percent': 6.0}
        self.assertEqual(get_market_data_signal(buy_metrics), 1)

        # Test SELL signal (strong negative price change)
        sell_metrics = {'price_change_24h_percent': -6.0}
        self.assertEqual(get_market_data_signal(sell_metrics), -1)

        # Test NEUTRAL signal (moderate change)
        neutral_metrics = {'price_change_24h_percent': 2.0}
        self.assertEqual(get_market_data_signal(neutral_metrics), 0)

if __name__ == '__main__':
    unittest.main()
