import unittest
import pandas as pd
from unittest.mock import patch
from src.execution.engine import simulate_trade_outcome

class TestExecutionEngine(unittest.TestCase):

    def test_simulate_trade_outcome(self):
        """Test the trade outcome simulation logic."""
        # Price went up
        price_up_df = pd.DataFrame({'Close': [100, 110]})
        self.assertEqual(simulate_trade_outcome('LONG', price_up_df), 'WIN')
        self.assertEqual(simulate_trade_outcome('SHORT', price_up_df), 'LOSS')

        # Price went down
        price_down_df = pd.DataFrame({'Close': [110, 100]})
        self.assertEqual(simulate_trade_outcome('LONG', price_down_df), 'LOSS')
        self.assertEqual(simulate_trade_outcome('SHORT', price_down_df), 'WIN')

        # Price stayed the same
        price_flat_df = pd.DataFrame({'Close': [100, 100]})
        self.assertEqual(simulate_trade_outcome('LONG', price_flat_df), 'LOSS')
        self.assertEqual(simulate_trade_outcome('SHORT', price_flat_df), 'LOSS')

# Note: Tests for make_decision were removed as the logic was moved to the AnalysisEngine.

if __name__ == '__main__':
    unittest.main()
