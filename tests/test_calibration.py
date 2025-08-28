import unittest
from unittest.mock import MagicMock
from src.analysis import AnalysisEngine
from src.strategies.confluence import ConfluenceStrategy

class TestAnalysisEngineCalibration(unittest.TestCase):

    def setUp(self):
        """Set up a sample engine for calibration tests."""
        # We mock the strategy that will be passed to the engine
        self.mock_strategy = MagicMock(spec=ConfluenceStrategy)
        self.engine = AnalysisEngine(strategy=self.mock_strategy)

    def test_long_signal_with_perfect_confluence(self):
        """
        Tests that the engine produces a LONG signal with a perfect,
        unequivocally bullish signal vector.
        """
        # We mock the strategy to return a strong LONG signal
        self.mock_strategy.analyze.return_value = 'LONG'

        # These signals are passed to the strategy, so we can use arbitrary values
        # as the strategy's behavior is mocked.
        dummy_signals = {'technical': 1, 'sentiment': 1, 'derivatives': 1, 'onchain': 1}
        decision = self.engine.analyze(dummy_signals)
        self.assertEqual(decision, 'LONG')

    def test_short_signal_with_perfect_confluence(self):
        """
        Tests that the engine produces a SHORT signal with a perfect,
        unequivocally bearish signal vector.
        """
        # We mock the strategy to return a strong SHORT signal
        self.mock_strategy.analyze.return_value = 'SHORT'

        # These signals are passed to the strategy, so we can use arbitrary values
        # as the strategy's behavior is mocked.
        dummy_signals = {'technical': -1, 'sentiment': -1, 'derivatives': -1, 'onchain': -1}
        decision = self.engine.analyze(dummy_signals)
        self.assertEqual(decision, 'SHORT')

if __name__ == '__main__':
    unittest.main()
