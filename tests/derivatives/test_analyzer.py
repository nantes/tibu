import unittest
from src.derivatives.analyzer import analyze_derivatives_data, get_derivatives_signal

class TestDerivativesAnalyzer(unittest.TestCase):

    def test_analyze_derivatives_data_success(self):
        """Test successful analysis of Kraken ticker data."""
        sample_ticker_data = {
            "v": ["1234.5", "5678.9"] # [<today>, <last 24 hours>]
        }
        metrics = analyze_derivatives_data(sample_ticker_data)
        self.assertIn('volume_24h', metrics)
        self.assertEqual(metrics['volume_24h'], 5678.9)

    def test_analyze_derivatives_data_invalid(self):
        """Test analysis with invalid or missing data."""
        self.assertEqual(analyze_derivatives_data({}), {})
        self.assertEqual(analyze_derivatives_data({'v': ['100']}), {}) # Malformed volume array
        self.assertEqual(analyze_derivatives_data({'v': ['abc', 'def']}), {}) # Not a float

    def test_get_derivatives_signal(self):
        """Test signal generation from derivatives metrics."""
        # The current logic always returns NEUTRAL (0)
        metrics = {'volume_24h': 10000}
        self.assertEqual(get_derivatives_signal(metrics), 0)

        # Test with missing data
        self.assertEqual(get_derivatives_signal({}), 0)

if __name__ == '__main__':
    unittest.main()
