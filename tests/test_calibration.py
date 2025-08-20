import unittest
from src.analysis import AnalysisEngine

class TestAnalysisEngineCalibration(unittest.TestCase):

    def test_long_signal_with_perfect_confluence(self):
        """
        Tests that the engine produces a LONG signal with a perfect,
        unequivocally bullish signal vector. This is a calibration test.
        """
        # Instantiate the engine, which will load the real config.json
        engine = AnalysisEngine()

        # Define the perfect bullish signal vector
        perfect_buy_signals = {
            'narrative': 1,
            'technical': 1,
            'sentiment': 1,
            'derivatives': 1,
            'microstructure': 1
        }

        # Analyze the signals and assert the decision
        decision = engine.analyze(perfect_buy_signals)
        self.assertEqual(decision, 'LONG',
                         f"Calibration failed for LONG: Engine returned {decision} with a perfect signal vector. "
                         f"Consider lowering 'confluence_threshold' in config.json.")

    def test_short_signal_with_perfect_confluence(self):
        """
        Tests that the engine produces a SHORT signal with a perfect,
        unequivocally bearish signal vector.
        """
        engine = AnalysisEngine()
        perfect_sell_signals = {
            'narrative': -1, 'technical': -1, 'sentiment': -1,
            'derivatives': -1, 'microstructure': -1
        }
        decision = engine.analyze(perfect_sell_signals)
        self.assertEqual(decision, 'SHORT',
                         f"Calibration failed for SHORT: Engine returned {decision} with a perfect signal vector. "
                         f"Consider lowering 'confluence_threshold' in config.json.")

if __name__ == '__main__':
    unittest.main()
