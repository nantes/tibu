import unittest
from unittest.mock import MagicMock
from src.signals.whale_alert import WhaleAlertAnalyzer

class TestWhaleShadowing(unittest.TestCase):
    def setUp(self):
        self.analyzer = WhaleAlertAnalyzer(turbulence_threshold_usd=1000)
        self.analyzer.fetcher = MagicMock()

    def test_whale_shadowing_bullish(self):
        """
        Test that massive Outflow (Accumulation) significantly greater than massive Inflow
        triggers Shadowing (0.5) instead of Evasion (-2.0).
        Ratio: 4000/1001 ~= 3.99 (> 3.0 threshold).
        """
        self.analyzer.fetcher.fetch_transactions.return_value = [
            # 1001 Inflow (Massive > 1000)
            {'amount_usd': 1001, 'from': {'owner_type': 'unknown'}, 'to': {'owner_type': 'exchange'}},
            # 4000 Outflow (Massive x4)
            {'amount_usd': 4000, 'from': {'owner_type': 'exchange'}, 'to': {'owner_type': 'unknown'}}
        ]

        signal = self.analyzer.get_signal("bitcoin")
        self.assertEqual(signal, 0.5, "Should return 0.5 (Bullish Shadowing) when Outflow dominates turbulence.")

    def test_whale_shadowing_bearish(self):
        """
        Test that massive Inflow (Dump) significantly greater than massive Outflow
        triggers Shadowing (-0.5) instead of Evasion (-2.0).
        Ratio: 4000/1001 ~= 3.99 (> 3.0 threshold).
        """
        self.analyzer.fetcher.fetch_transactions.return_value = [
            # 4000 Inflow (Massive x4)
            {'amount_usd': 4000, 'from': {'owner_type': 'unknown'}, 'to': {'owner_type': 'exchange'}},
            # 1001 Outflow (Massive > 1000)
            {'amount_usd': 1001, 'from': {'owner_type': 'exchange'}, 'to': {'owner_type': 'unknown'}}
        ]

        signal = self.analyzer.get_signal("bitcoin")
        self.assertEqual(signal, -0.5, "Should return -0.5 (Bearish Shadowing) when Inflow dominates turbulence.")

    def test_whale_evasion_still_active_on_conflict(self):
        """
        Test that if both flows are massive but the ratio is not decisive (< 3.0),
        the system still returns Evasion (-2.0).
        Ratio: 2500/1001 ~= 2.49 (< 3.0 threshold).
        """
        self.analyzer.fetcher.fetch_transactions.return_value = [
            # 1001 Inflow
            {'amount_usd': 1001, 'from': {'owner_type': 'unknown'}, 'to': {'owner_type': 'exchange'}},
            # 2500 Outflow
            {'amount_usd': 2500, 'from': {'owner_type': 'exchange'}, 'to': {'owner_type': 'unknown'}}
        ]

        signal = self.analyzer.get_signal("bitcoin")
        self.assertEqual(signal, -2.0, "Should return -2.0 (Evasion) when turbulence is high but indecisive.")
