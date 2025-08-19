import unittest
import pandas as pd
from src.derivatives.analyzer import analyze_derivatives_data, get_derivatives_signal

class TestDerivativesAnalyzer(unittest.TestCase):

    def test_get_derivatives_signal(self):
        """Test the derivatives signal generation."""
        # Test SELL signal (crowded longs)
        sell_metrics = {'avg_funding_rate': 0.0015, 'oi_percent_change': 15}
        self.assertEqual(get_derivatives_signal(sell_metrics), 'SELL')

        # Test BUY signal (crowded shorts)
        buy_metrics = {'avg_funding_rate': -0.0015, 'oi_percent_change': 15}
        self.assertEqual(get_derivatives_signal(buy_metrics), 'BUY')

        # Test NEUTRAL signal (low funding)
        neutral_fr_metrics = {'avg_funding_rate': 0.0005, 'oi_percent_change': 15}
        self.assertEqual(get_derivatives_signal(neutral_fr_metrics), 'NEUTRAL')

        # Test NEUTRAL signal (low OI change)
        neutral_oi_metrics = {'avg_funding_rate': 0.0015, 'oi_percent_change': 5}
        self.assertEqual(get_derivatives_signal(neutral_oi_metrics), 'NEUTRAL')

    def setUp(self):
        """Set up sample data for testing."""
        oi_data = {
            'sumOpenInterest': [100.0, 120.0, 150.0],
            'timestamp': pd.to_datetime(['2023-01-01', '2023-01-02', '2023-01-03'])
        }
        fr_data = {
            'fundingRate': [0.0001, 0.0002, 0.0003],
            'fundingTime': pd.to_datetime(['2023-01-01', '2023-01-02', '2023-01-03'])
        }

        self.sample_data = {
            'open_interest': pd.DataFrame(oi_data).set_index('timestamp'),
            'funding_rate': pd.DataFrame(fr_data).set_index('fundingTime')
        }

    def test_analyze_derivatives_data_success(self):
        """Test successful analysis of derivatives data."""
        metrics = analyze_derivatives_data(self.sample_data)

        # Expected: ((150 - 100) / 100) * 100 = 50.0
        self.assertIn('oi_percent_change', metrics)
        self.assertAlmostEqual(metrics['oi_percent_change'], 50.0)

        # Expected: (0.0001 + 0.0002 + 0.0003) / 3 = 0.0002
        self.assertIn('avg_funding_rate', metrics)
        self.assertAlmostEqual(metrics['avg_funding_rate'], 0.0002)

    def test_empty_input(self):
        """Test with empty or invalid input."""
        self.assertEqual(analyze_derivatives_data({}), {})
        self.assertEqual(analyze_derivatives_data({'open_interest': pd.DataFrame()}), {})
        self.assertEqual(analyze_derivatives_data("not a dict"), {})

    def test_empty_dataframes(self):
        """Test with empty DataFrames inside the input dict."""
        empty_data = {
            'open_interest': pd.DataFrame(columns=['sumOpenInterest']),
            'funding_rate': pd.DataFrame(columns=['fundingRate'])
        }
        metrics = analyze_derivatives_data(empty_data)
        self.assertEqual(metrics, {})

if __name__ == '__main__':
    unittest.main()
