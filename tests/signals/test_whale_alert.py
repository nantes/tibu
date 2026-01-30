import unittest
from unittest.mock import MagicMock, patch
from src.signals.whale_alert import WhaleAlertAnalyzer

class TestWhaleAlertAnalyzer(unittest.TestCase):
    def setUp(self):
        self.analyzer = WhaleAlertAnalyzer()
        # Mock the fetcher instance inside analyzer
        self.analyzer.fetcher = MagicMock()

    def test_get_signal_neutral_no_data(self):
        self.analyzer.fetcher.fetch_transactions.return_value = []
        signal = self.analyzer.get_signal("bitcoin")
        self.assertEqual(signal, 0.0)

    def test_get_signal_bearish_inflow(self):
        # Wallet -> Exchange (Inflow)
        transactions = [
            {
                "from": {"owner_type": "unknown"},
                "to": {"owner_type": "exchange"},
                "amount_usd": 1000000
            }
        ]
        self.analyzer.fetcher.fetch_transactions.return_value = transactions

        signal = self.analyzer.get_signal("bitcoin")
        # Inflow = 1M, Outflow = 0. Net = -1M. Total = 1M. Signal = -1.
        self.assertEqual(signal, -1.0)

    def test_get_signal_bullish_outflow(self):
        # Exchange -> Wallet (Outflow)
        transactions = [
            {
                "from": {"owner_type": "exchange"},
                "to": {"owner_type": "unknown"},
                "amount_usd": 1000000
            }
        ]
        self.analyzer.fetcher.fetch_transactions.return_value = transactions

        signal = self.analyzer.get_signal("bitcoin")
        # Inflow = 0, Outflow = 1M. Net = 1M. Total = 1M. Signal = 1.
        self.assertEqual(signal, 1.0)

    def test_get_signal_mixed(self):
        # 2M Outflow, 1M Inflow
        transactions = [
            {
                "from": {"owner_type": "exchange"},
                "to": {"owner_type": "unknown"},
                "amount_usd": 2000000
            },
            {
                "from": {"owner_type": "unknown"},
                "to": {"owner_type": "exchange"},
                "amount_usd": 1000000
            }
        ]
        self.analyzer.fetcher.fetch_transactions.return_value = transactions

        signal = self.analyzer.get_signal("bitcoin")
        # Inflow = 1M, Outflow = 2M. Net = 1M. Total = 3M. Signal = 1/3 = 0.33
        self.assertAlmostEqual(signal, 0.333333, places=5)

    def test_get_signal_internal_transfers_ignored(self):
        # Exchange -> Exchange (Neutral)
        transactions = [
            {
                "from": {"owner_type": "exchange"},
                "to": {"owner_type": "exchange"},
                "amount_usd": 5000000
            }
        ]
        self.analyzer.fetcher.fetch_transactions.return_value = transactions

        signal = self.analyzer.get_signal("bitcoin")
        self.assertEqual(signal, 0.0)

if __name__ == '__main__':
    unittest.main()
