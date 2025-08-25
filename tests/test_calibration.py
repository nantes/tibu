import unittest
from src.analysis import AnalysisEngine

class TestAnalysisEngineCalibration(unittest.TestCase):

    def setUp(self):
        """Set up a sample engine for calibration tests."""
        # Use standard, un-optimized weights for calibration
        self.test_weights = {
            "narrative": 1.0, "technical": 1.0, "sentiment": 1.0,
            "derivatives": 1.0, "microstructure": 1.0
        }
        # A threshold of 0.7 means at least 4/5 signals must agree (4/5 = 0.8)
        self.engine = AnalysisEngine(weights=self.test_weights, confluence_threshold=0.7)

    def test_long_signal_with_perfect_confluence(self):
        """
        Tests that the engine produces a LONG signal with a perfect,
        unequivocally bullish signal vector.
        """
        perfect_buy_signals = {
            'narrative': 1, 'technical': 1, 'sentiment': {'signal': 1, 'frenzy_mode_active': False},
            'derivatives': 1, 'microstructure': 1
        }
        decision = self.engine.analyze(perfect_buy_signals)
        self.assertEqual(decision, 'LONG')

    def test_short_signal_with_perfect_confluence(self):
        """
        Tests that the engine produces a SHORT signal with a perfect,
        unequivocally bearish signal vector.
        """
        perfect_sell_signals = {
            'narrative': -1, 'technical': -1, 'sentiment': {'signal': -1, 'frenzy_mode_active': False},
            'derivatives': -1, 'microstructure': -1
        }
        decision = self.engine.analyze(perfect_sell_signals)
        self.assertEqual(decision, 'SHORT')

if __name__ == '__main__':
    unittest.main()
