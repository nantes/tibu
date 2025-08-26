import unittest
from unittest.mock import MagicMock
from src.analysis import AnalysisEngine
from src.signals.echo import EchoAnalyzer

class TestAnalysisEngineCalibration(unittest.TestCase):

    def setUp(self):
        """Set up a sample engine for calibration tests."""
        # Use standard, un-optimized weights for calibration
        self.test_weights = {
            "technical": 1.0, "sentiment": 1.0, "derivatives": 1.0,
            "onchain": 1.0, "echo": 1.0, "volatility": 1.0
        }
        mock_echo_analyzer = MagicMock(spec=EchoAnalyzer)
        mock_echo_analyzer.generate_signal.return_value = 1 # Force a signal to test confluence
        self.engine = AnalysisEngine(weights=self.test_weights, echo_analyzer=mock_echo_analyzer)

    def test_long_signal_with_perfect_confluence(self):
        """
        Tests that the engine produces a LONG signal with a perfect,
        unequivocally bullish signal vector.
        """
        perfect_buy_signals = {
            'technical': 1, 'sentiment': {'signal': 1, 'frenzy_mode_active': False},
            'derivatives': 1, 'onchain': 1
        }
        decision = self.engine.analyze(perfect_buy_signals)
        self.assertEqual(decision, 'LONG')

    def test_short_signal_with_perfect_confluence(self):
        """
        Tests that the engine produces a SHORT signal with a perfect,
        unequivocally bearish signal vector.
        """
        # Ensure the mock echo analyzer gives a corresponding short signal
        self.engine.echo_analyzer.generate_signal.return_value = -1
        perfect_sell_signals = {
            'technical': -1, 'sentiment': {'signal': -1, 'frenzy_mode_active': False},
            'derivatives': -1, 'onchain': -1
        }
        decision = self.engine.analyze(perfect_sell_signals)
        self.assertEqual(decision, 'SHORT')

if __name__ == '__main__':
    unittest.main()
