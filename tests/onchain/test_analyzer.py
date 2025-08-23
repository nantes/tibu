import unittest
from src.onchain.analyzer import analyze_onchain_data
from src.signals.onchain import get_onchain_signal

class TestOnchainAnalyzer(unittest.TestCase):

    def test_analyze_onchain_data(self):
        """Test analysis with a mock Santiment data structure."""
        # Mock data with a significant outflow on the last day
        mock_data = {
            "exchange_inflow": [{'datetime': f'2025-08-{10+i}', 'value': 100} for i in range(15)],
            "exchange_outflow": [{'datetime': f'2025-08-{10+i}', 'value': 100} for i in range(14)] + [{'datetime': '2025-08-24', 'value': 10000}]
        }
        metrics = analyze_onchain_data(mock_data, window=14)
        self.assertAlmostEqual(metrics['mean_netflow'], 0)
        self.assertEqual(metrics['latest_netflow'], 100 - 10000) # inflow - outflow

    def test_get_onchain_signal(self):
        """Test the on-chain signal generation."""
        # SELL Signal: large positive netflow (inflow)
        sell_metrics = {'latest_netflow': 1000, 'mean_netflow': 0, 'std_dev_netflow': 100}
        self.assertEqual(get_onchain_signal(sell_metrics), -1)

        # BUY Signal: large negative netflow (outflow)
        buy_metrics = {'latest_netflow': -1000, 'mean_netflow': 0, 'std_dev_netflow': 100}
        self.assertEqual(get_onchain_signal(buy_metrics), 1)

        # NEUTRAL Signal
        neutral_metrics = {'latest_netflow': 50, 'mean_netflow': 0, 'std_dev_netflow': 100}
        self.assertEqual(get_onchain_signal(neutral_metrics), 0)

if __name__ == '__main__':
    unittest.main()
