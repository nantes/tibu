import unittest
from unittest.mock import MagicMock
from src.strategies.confluence import ConfluenceStrategy

class TestStrategyLogicSwitches(unittest.TestCase):
    def setUp(self):
        self.weights = {'technical': 1.0}
        self.echo_analyzer = MagicMock()
        self.echo_analyzer.generate_signal.return_value = 0
        self.ecosystem_analyzer = MagicMock()
        self.ecosystem_analyzer.generate_signal.return_value = 0

        # Base setup
        self.market_data = {
            'technical': 1,
            'volatility': 1,
            'microstructure': 0,
            'sentiment': {'signal': 0, 'frenzy_mode_active': False},
            'ecosystem': 0,
            'fear_greed': 0
        }

    def test_volatility_filter_switch(self):
        # Case 1: Volatility = 0 (Bad), Filter ENABLED (Default)
        self.market_data['volatility'] = 0
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_volatility_filter=1)
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'NEUTRAL', "Volatility filter should block trade when enabled")

        # Case 2: Volatility = 0 (Bad), Filter DISABLED
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_volatility_filter=0)
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'LONG', "Volatility filter should NOT block trade when disabled")

    def test_abyssal_override_switch(self):
        # Setup: Technical is SELL (-1), but Abyssal is BUY (1)
        self.market_data['technical'] = -1
        self.market_data['microstructure'] = 1

        # Case 1: Override ENABLED
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_abyssal_override=1)
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'LONG', "Abyssal override should force LONG")

        # Case 2: Override DISABLED
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_abyssal_override=0)
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'SHORT', "Without override, technical signal (-1) should dominate")

    def test_echo_signal_switch(self):
        self.echo_analyzer.generate_signal.return_value = 1

        # Case 1: Echo ENABLED
        # Note: Echo is not in weights, but ConfluenceStrategy puts it into market_data['echo']
        # Wait, echo is used if it is in weights?
        # Let's check logic: market_data['echo'] is populated.
        # Score calculation loops over weights keys.
        # So echo MUST be in weights to matter for score.
        self.weights['echo'] = 1.0

        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_echo_signal=1)
        strategy.analyze(self.market_data)
        self.assertEqual(self.market_data['echo'], 1, "Echo signal should be generated")

        # Case 2: Echo DISABLED
        self.market_data['echo'] = -999 # Reset or set to something else
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_echo_signal=0)
        strategy.analyze(self.market_data)
        self.assertEqual(self.market_data['echo'], 0, "Echo signal should be 0 when disabled")

    def test_ecosystem_veto_switch(self):
        # Setup: Technical LONG, Ecosystem VETO (-1)
        self.market_data['technical'] = 1
        self.market_data['ecosystem'] = -1

        # Case 1: Veto ENABLED
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_ecosystem_veto=1)
        result = strategy.analyze(self.market_data)
        # Score = 1.0. Penalty = 1.0. Final = 0.0 -> NEUTRAL
        self.assertEqual(result, 'NEUTRAL', "Ecosystem veto should penalize score to 0")

        # Case 2: Veto DISABLED
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_ecosystem_veto=0)
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'LONG', "Without veto, score stays high")

if __name__ == '__main__':
    unittest.main()
