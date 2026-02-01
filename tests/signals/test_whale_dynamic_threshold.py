import unittest
from unittest.mock import MagicMock, patch
from src.signals.whale_alert import WhaleAlertAnalyzer

class TestWhaleDynamicThreshold(unittest.TestCase):
    def setUp(self):
        self.mock_fetcher_patcher = patch('src.signals.whale_alert.WhaleAlertFetcher')
        self.mock_fetcher_cls = self.mock_fetcher_patcher.start()
        self.mock_fetcher = self.mock_fetcher_cls.return_value

        # Initialize Analyzer with specific parameters for testing
        # Base Shadow Threshold = 3.0
        # Volatility Sensitivity = 0.5
        # Turbulence Threshold = 1M
        self.analyzer = WhaleAlertAnalyzer(
            min_value_usd=1000,
            turbulence_threshold_usd=1000000,
            shadow_threshold=3.0,
            volatility_sensitivity=0.5
        )

    def tearDown(self):
        self.mock_fetcher_patcher.stop()

    def test_low_volatility_activates_shadowing(self):
        """
        Scenario: Low Volatility (0.5%).
        Effective Threshold = 3.0 + (0.5 * 0.5) = 3.25
        Whale Ratio = 3.5.
        Expected: Shadowing Activated (Signal +/- 0.5)
        """
        # Mock Transactions: Strictly > 1M to trigger Turbulence logic
        # Inflow: 3.5M
        # Outflow: 1.001M
        # Ratio = 3.5 / 1.001 ~= 3.49 > 3.25
        self.mock_fetcher.fetch_transactions.return_value = [
            {'amount_usd': 3500000, 'from': {'owner_type': 'wallet'}, 'to': {'owner_type': 'exchange'}}, # Inflow
            {'amount_usd': 1001000, 'from': {'owner_type': 'exchange'}, 'to': {'owner_type': 'wallet'}}, # Outflow
        ]

        volatility = 0.5
        signal = self.analyzer.get_signal('bitcoin', volatility=volatility)

        # Inflow > Outflow -> Bearish Shadowing
        self.assertEqual(signal, -0.5, "Should activate Shadowing (Bearish) in low volatility")

    def test_high_volatility_rejects_shadowing(self):
        """
        Scenario: High Volatility (5.0%).
        Effective Threshold = 3.0 + (5.0 * 0.5) = 5.5
        Whale Ratio = 3.5.
        Expected: Shadowing Rejected due to risk. Signal -2.0 (Danger)
        """
        # Mock Transactions: Strictly > 1M
        # Inflow: 3.5M
        # Outflow: 1.001M
        # Ratio ~= 3.49 < 5.5
        self.mock_fetcher.fetch_transactions.return_value = [
            {'amount_usd': 3500000, 'from': {'owner_type': 'wallet'}, 'to': {'owner_type': 'exchange'}}, # Inflow
            {'amount_usd': 1001000, 'from': {'owner_type': 'exchange'}, 'to': {'owner_type': 'wallet'}}, # Outflow
        ]

        volatility = 5.0
        signal = self.analyzer.get_signal('bitcoin', volatility=volatility)

        # Ratio < Effective Threshold -> Danger Signal
        self.assertEqual(signal, -2.0, "Should return Danger (-2.0) in high volatility despite clear dominance")

    def test_extreme_dominance_overcomes_volatility(self):
        """
        Scenario: High Volatility (5.0%) -> Effective Threshold 5.5
        Whale Ratio = 6.0.
        Expected: Shadowing Activated because dominance is overwhelming.
        """
        # Mock Transactions: Strictly > 1M
        # Inflow: 6.0M
        # Outflow: 1.001M
        # Ratio ~= 5.99 > 5.5
        self.mock_fetcher.fetch_transactions.return_value = [
            {'amount_usd': 6000000, 'from': {'owner_type': 'wallet'}, 'to': {'owner_type': 'exchange'}}, # Inflow
            {'amount_usd': 1001000, 'from': {'owner_type': 'exchange'}, 'to': {'owner_type': 'wallet'}}, # Outflow
        ]

        volatility = 5.0
        signal = self.analyzer.get_signal('bitcoin', volatility=volatility)

        self.assertEqual(signal, -0.5, "Extreme dominance should overcome high volatility")

if __name__ == '__main__':
    unittest.main()
