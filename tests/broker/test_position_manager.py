import unittest
from src.broker.position_manager import PositionManager

class TestPositionManager(unittest.TestCase):

    def setUp(self):
        self.pm = PositionManager()
        self.symbol = "BTCUSDT"

    def test_open_and_close_position(self):
        self.assertFalse(self.pm.has_open_position(self.symbol))
        opened = self.pm.open_position(self.symbol, 'LONG', 50000, 0.1, 55000, 45000)
        self.assertTrue(opened)
        self.assertTrue(self.pm.has_open_position(self.symbol))

        # No se puede abrir otra
        opened_again = self.pm.open_position(self.symbol, 'SHORT', 51000, 0.1, 50000, 52000)
        self.assertFalse(opened_again)

        closed_pos = self.pm.close_position(self.symbol)
        self.assertIsNotNone(closed_pos)
        self.assertEqual(closed_pos.symbol, self.symbol)
        self.assertFalse(self.pm.has_open_position(self.symbol))

    def test_long_position_exit_conditions(self):
        self.pm.open_position(self.symbol, 'LONG', 50000, 0.1, 55000, 49000)

        # Test TP
        self.assertEqual(self.pm.check_exit_conditions(self.symbol, 56000), 'TP')
        # Test SL
        self.assertEqual(self.pm.check_exit_conditions(self.symbol, 48000), 'SL')
        # Test no condition
        self.assertIsNone(self.pm.check_exit_conditions(self.symbol, 51000))

    def test_short_position_exit_conditions(self):
        self.pm.open_position(self.symbol, 'SHORT', 50000, 0.1, 45000, 51000)

        # Test TP
        self.assertEqual(self.pm.check_exit_conditions(self.symbol, 44000), 'TP')
        # Test SL
        self.assertEqual(self.pm.check_exit_conditions(self.symbol, 52000), 'SL')
        # Test no condition
        self.assertIsNone(self.pm.check_exit_conditions(self.symbol, 49000))

if __name__ == '__main__':
    unittest.main()
