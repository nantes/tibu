import unittest
from src.derivatives.analyzer import analyze_derivatives_data, get_derivatives_signal

class TestDerivativesAnalyzer(unittest.TestCase):

    def test_analyze_derivatives_data(self):
        """Test the analysis of the combined price and OI data."""
        # Scenario: Price up, OI up
        data1 = {
            'last_trade_price': 105, 'open_price_today': 100,
            'latest_open_interest': 1000, 'previous_open_interest': 900
        }
        metrics1 = analyze_derivatives_data(data1)
        self.assertTrue(metrics1['price_increased'])
        self.assertFalse(metrics1['price_decreased'])
        self.assertTrue(metrics1['oi_increased'])

        # Scenario: Price down, OI up
        data2 = {
            'last_trade_price': 95, 'open_price_today': 100,
            'latest_open_interest': 1000, 'previous_open_interest': 900
        }
        metrics2 = analyze_derivatives_data(data2)
        self.assertFalse(metrics2['price_increased'])
        self.assertTrue(metrics2['price_decreased'])
        self.assertTrue(metrics2['oi_increased'])

        # Scenario: Price up, OI down
        data3 = {
            'last_trade_price': 105, 'open_price_today': 100,
            'latest_open_interest': 800, 'previous_open_interest': 900
        }
        metrics3 = analyze_derivatives_data(data3)
        self.assertTrue(metrics3['price_increased'])
        self.assertFalse(metrics3['oi_increased'])

    def test_get_derivatives_signal(self):
        """Test the Avizor Protocol signal generation."""
        # SELL Signal: Price up, OI up
        sell_metrics = {'price_increased': True, 'price_decreased': False, 'oi_increased': True}
        self.assertEqual(get_derivatives_signal(sell_metrics), -1)

        # BUY Signal: Price down, OI up
        buy_metrics = {'price_increased': False, 'price_decreased': True, 'oi_increased': True}
        self.assertEqual(get_derivatives_signal(buy_metrics), 1)

        # NEUTRAL Signal: Price up, OI down
        neutral_metrics1 = {'price_increased': True, 'price_decreased': False, 'oi_increased': False}
        self.assertEqual(get_derivatives_signal(neutral_metrics1), 0)

        # NEUTRAL Signal: Price down, OI down
        neutral_metrics2 = {'price_increased': False, 'price_decreased': True, 'oi_increased': False}
        self.assertEqual(get_derivatives_signal(neutral_metrics2), 0)

        # NEUTRAL Signal: Missing data
        neutral_metrics3 = {'price_increased': True} # Missing OI data
        self.assertEqual(get_derivatives_signal(neutral_metrics3), 0)

if __name__ == '__main__':
    unittest.main()
