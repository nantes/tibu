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
            'fear_greed': 0,
            'whale_alert': 0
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

    def test_abyssal_vision_modes(self):
        # Setup: Technical is SELL (-1), but Abyssal is BUY (1)
        self.market_data['technical'] = -1
        self.market_data['microstructure'] = 1

        # Case 1: Absolute Override
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, abyssal_vision_mode='absolute_override')
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'LONG', "Abyssal override should force LONG")

        # Case 2: Off
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, abyssal_vision_mode='off')
        result = strategy.analyze(self.market_data)
        # Assuming technical -1 * weight 1 = score -1. Total weight 1. Result SHORT.
        self.assertEqual(result, 'SHORT', "Without override, technical signal (-1) should dominate")

        # Case 3: Booster
        # Technical -1. Microstructure +1.
        # If booster adds +0.5 to Normalized Score.
        # Normalized Score without booster = -1 / 1 = -1.
        # With booster = -1 + 0.5 = -0.5.
        # Threshold is 0.7. Result should be NEUTRAL (-0.5 > -0.7).
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, abyssal_vision_mode='booster', confluence_threshold=0.7)
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'NEUTRAL', "Booster should move score from SHORT to NEUTRAL")

    def test_abyssal_legacy_compatibility(self):
        # Setup: Technical is SELL (-1), but Abyssal is BUY (1)
        self.market_data['technical'] = -1
        self.market_data['microstructure'] = 1

        # Legacy: use_abyssal_override=1 -> absolute_override
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_abyssal_override=1)
        self.assertEqual(strategy.abyssal_vision_mode, 'absolute_override')
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'LONG')

        # Legacy: use_abyssal_override=0 -> off
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_abyssal_override=0)
        self.assertEqual(strategy.abyssal_vision_mode, 'off')

    def test_whale_reaction_switch(self):
        self.market_data['whale_alert'] = -2.0
        self.market_data['technical'] = 1 # Strong signal otherwise

        # Case 1: Evade (Default)
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, whale_event_reaction='evade')
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'NEUTRAL', "Whale evasion should trigger NEUTRAL")

        # Case 2: Ignore
        # Whale alert not in weights, so it contributes 0. Technical contributes 1.
        # Score = 1. Normalized = 1. Result LONG.
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, whale_event_reaction='ignore')
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'LONG', "Whale evasion ignored should allow trading")

    def test_echo_signal_switch(self):
        self.echo_analyzer.generate_signal.return_value = 1
        self.weights['echo'] = 1.0

        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_echo_signal=1)
        strategy.analyze(self.market_data)
        self.assertEqual(self.market_data['echo'], 1, "Echo signal should be generated")

        # Case 2: Echo DISABLED
        self.market_data['echo'] = -999
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_echo_signal=0)
        strategy.analyze(self.market_data)
        self.assertEqual(self.market_data['echo'], 0, "Echo signal should be 0 when disabled")

    def test_ecosystem_veto_switch(self):
        self.market_data['technical'] = 1
        self.market_data['ecosystem'] = -1

        # Case 1: Veto ENABLED
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_ecosystem_veto=1)
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'NEUTRAL', "Ecosystem veto should penalize score")

        # Case 2: Veto DISABLED
        strategy = ConfluenceStrategy(self.weights, self.echo_analyzer, self.ecosystem_analyzer, use_ecosystem_veto=0)
        result = strategy.analyze(self.market_data)
        self.assertEqual(result, 'LONG', "Without veto, score stays high")

if __name__ == '__main__':
    unittest.main()
