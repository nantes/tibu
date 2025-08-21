import unittest
import pandas as pd
import numpy as np
from src.analysis import AnalysisEngine

class TestAnalysisEngine(unittest.TestCase):

    def setUp(self):
        """Set up a sample engine for testing."""
        self.test_weights = {
            "technical": 1.5, "sentiment": 1.2, "narrative": 1.0,
            "derivatives": 1.3, "microstructure": 0.8
        }
        self.engine = AnalysisEngine(weights=self.test_weights, confluence_threshold=0.7)

    def test_analyze_long_signal(self):
        """Test the analyze method for a clear LONG signal."""
        # Score = (1*1.5 + 1*1.2 + 1*1.0 + 1*1.3 + 0*0.8) = 5.0
        # Total Weight = 5.8
        # Normalized = 5.0 / 5.8 = 0.86 > 0.7 -> LONG
        market_data = {'technical': 1, 'sentiment': 1, 'narrative': 1, 'derivatives': 1, 'microstructure': 0}
        self.assertEqual(self.engine.analyze(market_data), 'LONG')

    def test_analyze_short_signal(self):
        """Test the analyze method for a clear SHORT signal."""
        # Score = (-1*1.5 - 1*1.2 - 1*1.3 - 1*0.8) = -4.8
        # Normalized = -4.8 / 5.8 = -0.82 < -0.7 -> SHORT
        market_data = {'technical': -1, 'sentiment': -1, 'narrative': 0, 'derivatives': -1, 'microstructure': -1}
        self.assertEqual(self.engine.analyze(market_data), 'SHORT')

    def test_analyze_neutral_signal(self):
        """Test the analyze method for a NEUTRAL signal (below threshold)."""
        # Score = (1*1.5 - 1*1.2 + 1*0.8) = 1.1
        # Normalized = 1.1 / 5.8 = 0.18 < 0.7 -> NEUTRAL
        market_data = {'technical': 1, 'sentiment': -1, 'narrative': 0, 'derivatives': 0, 'microstructure': 1}
        self.assertEqual(self.engine.analyze(market_data), 'NEUTRAL')

    def test_get_technical_signal_internal_method(self):
        """Test the internal technical signal logic."""
        # This test now checks the internal method of the class
        # It doesn't use the weights from setUp, which is fine.
        engine = AnalysisEngine(weights={})
        buy_df = pd.DataFrame({'Close': np.linspace(100, 110, 25)}) # Ensure enough data points
        sell_df = pd.DataFrame({'Close': np.linspace(110, 100, 25)})
        self.assertEqual(engine.get_technical_signal(buy_df), 1)
        self.assertEqual(engine.get_technical_signal(sell_df), -1)

if __name__ == '__main__':
    unittest.main()
