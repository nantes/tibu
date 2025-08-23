import unittest
from src.derivatives.analyzer import analyze_derivatives_data
from src.signals.derivatives import get_derivatives_signal

class TestDerivativesAnalyzer(unittest.TestCase):

    def test_analyze_derivatives_data(self):
        """Test analysis with a mock Santiment data structure."""
        # Mock data representing: Price up, OI up, Funding positive
        mock_data = {
            "ohlcv": [{'open': 100, 'close': 100}, {'open': 100, 'close': 105}],
            "open_interest": [{'value': 900}, {'value': 1000}],
            "funding_rate": [{'value': 0.001}]
        }
        metrics = analyze_derivatives_data(mock_data)
        self.assertTrue(metrics['price_increased'])
        self.assertTrue(metrics['oi_increased'])
        self.assertTrue(metrics['funding_rate_positive'])

    def test_get_derivatives_signal(self):
        """Test the full Avizor Protocol signal generation."""
        # SELL Signal: Price up, OI up, Funding positive
        sell_metrics = {'price_increased': True, 'oi_increased': True, 'funding_rate_positive': True, 'price_decreased': False, 'funding_rate_negative': False}
        self.assertEqual(get_derivatives_signal(sell_metrics), -1)

        # BUY Signal: Price down, OI up, Funding negative
        buy_metrics = {'price_decreased': True, 'oi_increased': True, 'funding_rate_negative': True, 'price_increased': False, 'funding_rate_positive': False}
        self.assertEqual(get_derivatives_signal(buy_metrics), 1)

        # NEUTRAL Signal: One condition is missing
        neutral_metrics = {'price_increased': True, 'oi_increased': False, 'funding_rate_positive': True, 'price_decreased': False, 'funding_rate_negative': False}
        self.assertEqual(get_derivatives_signal(neutral_metrics), 0)

if __name__ == '__main__':
    unittest.main()
