import unittest
from src.derivatives.analyzer import analyze_derivatives_data, get_derivatives_signal, EXTREME_FUNDING_RATE_THRESHOLD

class TestDerivativesAnalyzer(unittest.TestCase):

    def test_analyze_derivatives_data(self):
        """Test the analysis of the combined price, OI, and funding rate data."""
        data = {
            'last_trade_price': 105, 'open_price_today': 100,
            'latest_open_interest': 1000, 'previous_open_interest': 900,
            'funding_rate': 0.1 # Positive funding
        }
        metrics = analyze_derivatives_data(data)
        self.assertTrue(metrics['price_increased'])
        self.assertTrue(metrics['oi_increased'])
        self.assertTrue(metrics['funding_rate_positive'])
        self.assertFalse(metrics['funding_rate_negative'])

    def test_get_derivatives_signal(self):
        """Test the full Avizor Protocol signal generation."""
        # SELL Signal: Price up, OI up, Funding positive
        sell_metrics = {
            'price_increased': True, 'oi_increased': True, 'funding_rate_positive': True,
            'price_decreased': False, 'funding_rate_negative': False
        }
        self.assertEqual(get_derivatives_signal(sell_metrics), -1)

        # BUY Signal: Price down, OI up, Funding negative
        buy_metrics = {
            'price_decreased': True, 'oi_increased': True, 'funding_rate_negative': True,
            'price_increased': False, 'funding_rate_positive': False
        }
        self.assertEqual(get_derivatives_signal(buy_metrics), 1)

        # --- NEUTRAL Signal tests ---
        # Condition met, but funding rate is not extreme
        neutral_funding = {
            'price_increased': True, 'oi_increased': True, 'funding_rate_positive': False
        }
        self.assertEqual(get_derivatives_signal(neutral_funding), 0)

        # Condition met, but OI is down
        neutral_oi = {
            'price_increased': True, 'oi_increased': False, 'funding_rate_positive': True
        }
        self.assertEqual(get_derivatives_signal(neutral_oi), 0)

        # Missing data
        neutral_missing = {'price_increased': True, 'oi_increased': True}
        self.assertEqual(get_derivatives_signal(neutral_missing), 0)

if __name__ == '__main__':
    unittest.main()
