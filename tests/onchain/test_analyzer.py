import unittest
from src.onchain.analyzer import analyze_netflow_data, get_onchain_signal

class TestOnchainAnalyzer(unittest.TestCase):

    def setUp(self):
        """Set up sample data for testing."""
        # 14 days of 'normal' data with a mean around 0
        self.normal_data = [{'v': (i % 2 - 0.5) * 100} for i in range(14)] # Alternates between -50 and 50

    def test_analyze_netflow_data(self):
        """Test the analysis of netflow data."""
        # Add a 15th point for the latest value
        test_data = self.normal_data + [{'v': 1000}]
        metrics = analyze_netflow_data(test_data, window=14)

        self.assertIn('latest_netflow', metrics)
        self.assertEqual(metrics['latest_netflow'], 1000)
        self.assertAlmostEqual(metrics['mean_netflow'], 0)
        self.assertGreater(metrics['std_dev_netflow'], 0)

    def test_get_onchain_signal(self):
        """Test the on-chain signal generation."""
        # SELL Signal: large positive netflow (inflow)
        sell_metrics = {'latest_netflow': 1000, 'mean_netflow': 0, 'std_dev_netflow': 100}
        self.assertEqual(get_onchain_signal(sell_metrics), -1)

        # BUY Signal: large negative netflow (outflow)
        buy_metrics = {'latest_netflow': -1000, 'mean_netflow': 0, 'std_dev_netflow': 100}
        self.assertEqual(get_onchain_signal(buy_metrics), 1)

        # NEUTRAL Signal: value is not significant
        neutral_metrics = {'latest_netflow': 50, 'mean_netflow': 0, 'std_dev_netflow': 100}
        self.assertEqual(get_onchain_signal(neutral_metrics), 0)

        # NEUTRAL Signal: inflow is not significant enough
        neutral_inflow = {'latest_netflow': 140, 'mean_netflow': 0, 'std_dev_netflow': 100}
        self.assertEqual(get_onchain_signal(neutral_inflow), 0)

        # NEUTRAL Signal: latest value is positive, but mean is also high
        neutral_high_mean = {'latest_netflow': 160, 'mean_netflow': 100, 'std_dev_netflow': 50}
        # 160 is not > (100 + 1.5 * 50)
        self.assertEqual(get_onchain_signal(neutral_high_mean), 0)

if __name__ == '__main__':
    unittest.main()
