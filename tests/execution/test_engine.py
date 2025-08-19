import unittest
from src.execution.engine import make_decision

class TestExecutionEngine(unittest.TestCase):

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
