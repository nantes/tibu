import unittest
from src.risk.position_sizer import calculate_position_size

class TestPositionSizer(unittest.TestCase):

    def test_calculate_position_size_btc(self):
        """Test position sizing for BTC with 3 decimal precision."""
        size = calculate_position_size(
            account_balance_usdt=1000.0,
            risk_per_trade_pct=0.01,
            entry_price=50000.0,
            stop_loss_price=49000.0,
            symbol='BTC_USDT'
        )
        # risk_amount = 1000 * 0.01 = 10 USDT
        # usdt_per_tick = 50000 - 49000 = 1000
        # quantity = 10 / 1000 = 0.01
        # Rounded to 3 decimals -> 0.010
        self.assertEqual(size, 0.010)

    def test_calculate_position_size_eth(self):
        """Test position sizing for ETH with 2 decimal precision."""
        size = calculate_position_size(
            account_balance_usdt=1000.0,
            risk_per_trade_pct=0.01,
            entry_price=4000.0,
            stop_loss_price=3900.0,
            symbol='ETH_USDT'
        )
        # risk_amount = 1000 * 0.01 = 10 USDT
        # usdt_per_tick = 4000 - 3900 = 100
        # quantity = 10 / 100 = 0.1
        # Rounded to 2 decimals -> 0.10
        self.assertEqual(size, 0.10)

    def test_calculate_position_size_altcoin(self):
        """Test position sizing for an altcoin with 1 decimal precision."""
        size = calculate_position_size(
            account_balance_usdt=1000.0,
            risk_per_trade_pct=0.01,
            entry_price=150.0,
            stop_loss_price=145.0,
            symbol='SOL_USDT'
        )
        # risk_amount = 1000 * 0.01 = 10 USDT
        # usdt_per_tick = 150 - 145 = 5
        # quantity = 10 / 5 = 2.0
        # Rounded to 1 decimal -> 2.0
        self.assertEqual(size, 2.0)

    def test_zero_division_error(self):
        """Test that position size is 0 if entry and stop loss are the same."""
        size = calculate_position_size(
            account_balance_usdt=1000.0,
            risk_per_trade_pct=0.01,
            entry_price=50000.0,
            stop_loss_price=50000.0,
            symbol='BTC_USDT'
        )
        self.assertEqual(size, 0.0)

if __name__ == '__main__':
    unittest.main()
