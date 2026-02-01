import unittest
from unittest.mock import MagicMock
from src.signals.whale_alert import WhaleAlertAnalyzer
from src.strategies.confluence import ConfluenceStrategy

class TestWhaleEvasion(unittest.TestCase):
    def test_whale_alert_turbulence_detection(self):
        """
        Verify that WhaleAlertAnalyzer detects turbulence (high inflow AND outflow)
        and returns the danger signal -2.0.
        """
        analyzer = WhaleAlertAnalyzer(turbulence_threshold_usd=1000)

        # Mock fetcher to return contradictory massive flows
        analyzer.fetcher = MagicMock()
        analyzer.fetcher.fetch_transactions.return_value = [
            # Massive Inflow (Wallet -> Exchange)
            {
                'amount_usd': 2000,
                'from': {'owner_type': 'unknown'},
                'to': {'owner_type': 'exchange'}
            },
            # Massive Outflow (Exchange -> Wallet)
            {
                'amount_usd': 2000,
                'from': {'owner_type': 'exchange'},
                'to': {'owner_type': 'unknown'}
            }
        ]

        signal = analyzer.get_signal("bitcoin")
        self.assertEqual(signal, -2.0, "Should return -2.0 (Danger) when both flows exceed threshold.")

    def test_strategy_aborts_on_turbulence(self):
        """
        Verify that ConfluenceStrategy aborts immediately if whale_alert is -2.0,
        even if other signals are strongly bullish.
        """
        # Setup strategy with dummy analyzers
        strategy = ConfluenceStrategy(
            weights={'technical': 1.0, 'whale_alert': 1.0},
            echo_analyzer=MagicMock(),
            ecosystem_analyzer=MagicMock()
        )

        # Market data: Strong Technicals (Buy), but Whale Turbulence (Danger)
        market_data = {
            'technical': 1.0,        # Super Bullish
            'sentiment': 1.0,        # Super Bullish
            'whale_alert': -2.0,     # DANGER / TURBULENCE
            'volatility': 1          # Volatility OK
        }

        decision = strategy.analyze(market_data)
        self.assertEqual(decision, "NEUTRAL", "Strategy should abort (NEUTRAL) on whale turbulence.")

    def test_strategy_proceeds_normal_on_calm_waters(self):
        """
        Verify that Strategy works normally when whale alert is normal.
        """
        strategy = ConfluenceStrategy(
            weights={'technical': 1.0},
            echo_analyzer=MagicMock(),
            ecosystem_analyzer=MagicMock()
        )

        # Bullish scenario
        market_data = {
            'technical': 1.0,
            'whale_alert': 0.5, # Normal Accumulation
            'volatility': 1
        }

        # Mock ecosystem/echo to avoid noise
        strategy.echo_analyzer.generate_signal.return_value = 0
        strategy.ecosystem_analyzer.generate_signal.return_value = 0

        # Should result in LONG (Score 1.0 > 0.7)
        decision = strategy.analyze(market_data)
        self.assertEqual(decision, "LONG")

if __name__ == '__main__':
    unittest.main()
