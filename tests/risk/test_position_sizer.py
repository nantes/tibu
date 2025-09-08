import unittest
from src.risk.position_sizer import calculate_position_size

class TestPositionSizer(unittest.TestCase):

    def test_calculate_position_size_btc(self):
        """Test position sizing for BTC with 5 decimal precision."""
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
        # floored to 5 decimals -> 0.01000
        self.assertEqual(size, 0.01000)

    def test_calculate_position_size_eth(self):
        """Test position sizing for ETH with 4 decimal precision."""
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
        # floored to 4 decimals -> 0.1000
        self.assertEqual(size, 0.1000)

    def test_calculate_position_size_altcoin(self):
        """Test position sizing for an altcoin with 2 decimal precision."""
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
        # floored to 2 decimals -> 2.00
        self.assertEqual(size, 2.00)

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

    def test_small_position_size_for_btc(self):
        """Test that a small position size for BTC is not rounded to zero."""
        # This is the scenario that caused the bug
        account_balance_usdt = 17.19
        risk_per_trade_pct = 0.01
        entry_price = 60000.0
        stop_loss_price = 58800.0  # 2% stop loss
        symbol = "BTCUSDT"

        size = calculate_position_size(
            account_balance_usdt, risk_per_trade_pct, entry_price, stop_loss_price, symbol
        )
        # Expected raw quantity: (17.19 * 0.01) / (60000 - 58800) = 0.1719 / 1200 = 0.00014325
        # Expected floored quantity (precision 5): 0.00014
        self.assertEqual(size, 0.00014)
        self.assertGreater(size, 0)

if __name__ == '__main__':
    unittest.main()
