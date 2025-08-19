import unittest
import pandas as pd
from src.execution.engine import make_decision, simulate_trade_outcome

class TestExecutionEngine(unittest.TestCase):

    def test_simulate_trade_outcome(self):
        """Test the trade outcome simulation logic."""
        # Price went up
        price_up_df = pd.DataFrame({'Close': [100, 110]})
        self.assertEqual(simulate_trade_outcome('EXECUTE_LONG', price_up_df), 'WIN')
        self.assertEqual(simulate_trade_outcome('EXECUTE_SHORT', price_up_df), 'LOSS')

        # Price went down
        price_down_df = pd.DataFrame({'Close': [110, 100]})
        self.assertEqual(simulate_trade_outcome('EXECUTE_LONG', price_down_df), 'LOSS')
        self.assertEqual(simulate_trade_outcome('EXECUTE_SHORT', price_down_df), 'WIN')

        # Price stayed the same
        price_flat_df = pd.DataFrame({'Close': [100, 100]})
        self.assertEqual(simulate_trade_outcome('EXECUTE_LONG', price_flat_df), 'LOSS')
        self.assertEqual(simulate_trade_outcome('EXECUTE_SHORT', price_flat_df), 'LOSS')

    def test_make_decision_long(self):
        """Test EXECUTE_LONG decision with sufficient BUY signals."""
        # 3 BUY signals
        signals_3_buy = ['BUY', 'BUY', 'NEUTRAL', 'BUY']
        self.assertEqual(make_decision(signals_3_buy), 'EXECUTE_LONG')

        # 4 BUY signals
        signals_4_buy = ['BUY', 'BUY', 'BUY', 'BUY']
        self.assertEqual(make_decision(signals_4_buy), 'EXECUTE_LONG')

    def test_make_decision_short(self):
        """Test EXECUTE_SHORT decision with sufficient SELL signals."""
        # 3 SELL signals
        signals_3_sell = ['SELL', 'NEUTRAL', 'SELL', 'SELL']
        self.assertEqual(make_decision(signals_3_sell), 'EXECUTE_SHORT')

        # 4 SELL signals
        signals_4_sell = ['SELL', 'SELL', 'SELL', 'SELL']
        self.assertEqual(make_decision(signals_4_sell), 'EXECUTE_SHORT')

    def test_make_decision_hold(self):
        """Test HOLD decision with insufficient signal confluence."""
        # Mixed signals
        signals_mixed = ['BUY', 'SELL', 'NEUTRAL', 'BUY']
        self.assertEqual(make_decision(signals_mixed), 'HOLD')

        # Only 2 BUY signals
        signals_2_buy = ['BUY', 'NEUTRAL', 'NEUTRAL', 'BUY']
        self.assertEqual(make_decision(signals_2_buy), 'HOLD')

        # Only 2 SELL signals
        signals_2_sell = ['SELL', 'NEUTRAL', 'SELL', 'NEUTRAL']
        self.assertEqual(make_decision(signals_2_sell), 'HOLD')

        # Empty input
        self.assertEqual(make_decision([]), 'HOLD')

if __name__ == '__main__':
    unittest.main()
