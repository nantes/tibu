import unittest
import os
import sqlite3
import pandas as pd
import time
from unittest.mock import patch, MagicMock, ANY
from src.broker.position_manager import check_and_update_trades, PositionManager
from src.config.manager import ConfigManager
from src.database.manager import initialize_database

class TestCheckAndUpdateTrades(unittest.TestCase):

    def setUp(self):
        self.test_dir = "tests/temp_data"
        os.makedirs(self.test_dir, exist_ok=True)
        self.db_file = os.path.join(self.test_dir, "test_pos_manager.db")

        if os.path.exists(self.db_file):
            try:
                os.remove(self.db_file)
            except Exception:
                pass

        initialize_database(db_path=self.db_file)
        self.conn = sqlite3.connect(self.db_file)
        # Ensure table is clean even if file persists
        self.conn.execute("DELETE FROM trade_log")
        self.conn.commit()

        self.mock_config_manager = MagicMock(spec=ConfigManager)
        self.mock_config_manager.get_stop_loss_pct.return_value = 0.02 # 2%
        self.mock_config_manager.get_take_profit_pct.return_value = 0.05 # 5%

    def tearDown(self):
        self.conn.close()
        time.sleep(0.1)
        if os.path.exists(self.test_dir):
            import shutil
            try:
                shutil.rmtree(self.test_dir)
            except Exception:
                pass

    def _insert_pending_trade(self, trade_id, decision, entry_price):
        """Helper to insert a trade into the test DB."""
        from datetime import datetime, timezone
        timestamp = datetime.now(timezone.utc).isoformat()
        sql = "INSERT INTO trade_log (trade_id, timestamp, decision, outcome, entry_price) VALUES (?, ?, ?, 'PENDING', ?)"
        self.conn.cursor().execute(sql, (trade_id, timestamp, decision, entry_price))
        self.conn.commit()

    @patch('src.broker.position_manager.update_trade_outcome')
    def test_long_trade_hits_tp(self, mock_update_trade):
        """Test a LONG trade closes as a WIN when TP is hit."""
        self._insert_pending_trade(10, 'LONG', 100.0)

        with patch('src.broker.position_manager.DB_FILE', self.db_file):
            check_and_update_trades(current_price=105.0, config_manager=self.mock_config_manager)

        mock_update_trade.assert_called_once_with(10, 'WIN', exit_price=ANY, pnl_percent=ANY)

    @patch('src.broker.position_manager.update_trade_outcome')
    def test_long_trade_hits_sl(self, mock_update_trade):
        """Test a LONG trade closes as a LOSS when SL is hit."""
        self._insert_pending_trade(20, 'LONG', 100.0)

        with patch('src.broker.position_manager.DB_FILE', self.db_file):
            check_and_update_trades(current_price=98.0, config_manager=self.mock_config_manager)

        mock_update_trade.assert_called_once_with(20, 'LOSS', exit_price=ANY, pnl_percent=ANY)

    @patch('src.broker.position_manager.update_trade_outcome')
    def test_short_trade_hits_tp(self, mock_update_trade):
        """Test a SHORT trade closes as a WIN when TP is hit."""
        self._insert_pending_trade(30, 'SHORT', 100.0)

        with patch('src.broker.position_manager.DB_FILE', self.db_file):
            check_and_update_trades(current_price=95.0, config_manager=self.mock_config_manager)

        mock_update_trade.assert_called_once_with(30, 'WIN', exit_price=ANY, pnl_percent=ANY)

    @patch('src.broker.position_manager.update_trade_outcome')
    def test_short_trade_hits_sl(self, mock_update_trade):
        """Test a SHORT trade closes as a LOSS when SL is hit."""
        self._insert_pending_trade(40, 'SHORT', 100.0)

        with patch('src.broker.position_manager.DB_FILE', self.db_file):
            check_and_update_trades(current_price=102.0, config_manager=self.mock_config_manager)

        mock_update_trade.assert_called_once_with(40, 'LOSS', exit_price=ANY, pnl_percent=ANY)

    @patch('src.broker.position_manager.update_trade_outcome')
    def test_no_update_if_no_target_hit(self, mock_update_trade):
        """Test no update happens if price is between SL and TP."""
        self._insert_pending_trade(50, 'LONG', 100.0)

        with patch('src.broker.position_manager.DB_FILE', self.db_file):
            check_and_update_trades(current_price=101.0, config_manager=self.mock_config_manager)

        mock_update_trade.assert_not_called()

if __name__ == '__main__':
    unittest.main()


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