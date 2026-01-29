import unittest
import sys
import os

# Ensure src is in path
sys.path.append(os.getcwd())

from src.onchain.analyzer import analyze_onchain_data
from src.signals.onchain import get_onchain_signal

class TestOnchainAnalyzer(unittest.TestCase):

    def test_analyze_onchain_data(self):
        """Test analysis with a mock Santiment data structure including whales."""
        # Mock data with a significant outflow on the last day
        # Add variance to whale data to ensure std_dev > 0
        mock_data = {
            "exchange_inflow": [{'datetime': f'2025-08-{10+i}', 'value': 100} for i in range(15)],
            "exchange_outflow": [{'datetime': f'2025-08-{10+i}', 'value': 100} for i in range(14)] + [{'datetime': '2025-08-24', 'value': 10000}],
            "whale_100k": [{'datetime': f'2025-08-{10+i}', 'value': 5 + (i % 2)} for i in range(14)] + [{'datetime': '2025-08-24', 'value': 50}],
            "whale_1m": [{'datetime': f'2025-08-{10+i}', 'value': 1} for i in range(15)]
        }
        metrics = analyze_onchain_data(mock_data, window=14)

        # Netflow check
        self.assertAlmostEqual(metrics['mean_netflow'], 0)
        self.assertEqual(metrics['latest_netflow'], 100 - 10000) # inflow - outflow

        # Whale check
        self.assertIsNotNone(metrics['z_score_whale_100k'])
        # Last value 50 is much higher than mean ~5.5 -> High Z-score
        self.assertTrue(metrics['z_score_whale_100k'] > 2.0)

        self.assertIsNotNone(metrics['z_score_whale_1m'])
        self.assertAlmostEqual(metrics['std_dev_whale_1m'], 0) # All values are 1, so std dev is 0
        self.assertEqual(metrics['z_score_whale_1m'], 0.0)

    def test_get_onchain_signal_basic(self):
        """Test the basic on-chain signal generation (no whale frenzy)."""
        # SELL Signal: large positive netflow (inflow) Z > 1.5
        sell_metrics = {'latest_netflow': 1200, 'mean_netflow': 1000, 'std_dev_netflow': 100} # Z=2.0
        self.assertEqual(get_onchain_signal(sell_metrics), -1)

        # BUY Signal: large negative netflow (outflow) Z < -1.5
        buy_metrics = {'latest_netflow': 800, 'mean_netflow': 1000, 'std_dev_netflow': 100} # Z=-2.0
        self.assertEqual(get_onchain_signal(buy_metrics), 1)

        # NEUTRAL Signal: Z between -1.5 and 1.5
        neutral_metrics = {'latest_netflow': 1100, 'mean_netflow': 1000, 'std_dev_netflow': 100} # Z=1.0
        self.assertEqual(get_onchain_signal(neutral_metrics), 0)

    def test_whale_amplifier(self):
        """Test that high whale activity lowers the threshold."""
        # Netflow Z-score = 1.0 (normally neutral, as 1.0 < 1.5)
        metrics = {
            'latest_netflow': 110,
            'mean_netflow': 100,
            'std_dev_netflow': 10, # Z = (110-100)/10 = 1.0
            'z_score_whale_100k': 0.0,
            'z_score_whale_1m': 0.0
        }

        # Without whales -> Neutral
        self.assertEqual(get_onchain_signal(metrics), 0)

        # With Whale Frenzy -> SHORT (Threshold becomes 0.8)
        metrics['z_score_whale_100k'] = 2.5
        self.assertEqual(get_onchain_signal(metrics), -1)

        # Test Short side amplification (Buy Signal)
        # Netflow Z-score = -1.0 (normally neutral)
        metrics_buy = {
            'latest_netflow': 90,
            'mean_netflow': 100,
            'std_dev_netflow': 10, # Z = -1.0
            'z_score_whale_100k': 2.5 # Frenzy
        }
        # With Frenzy -> BUY (Threshold is 0.8, so -1.0 < -0.8)
        self.assertEqual(get_onchain_signal(metrics_buy), 1)

if __name__ == '__main__':
    unittest.main()
