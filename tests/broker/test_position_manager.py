import unittest
import os
import sqlite3
import pandas as pd
from unittest.mock import patch, MagicMock
from src.broker.position_manager import check_and_update_trades
from src.config.manager import ConfigManager
from src.database.manager import initialize_database

class TestPositionManager(unittest.TestCase):

    def setUp(self):
        self.test_dir = "tests/temp_data"
        os.makedirs(self.test_dir, exist_ok=True)
        self.db_file = os.path.join(self.test_dir, "test_pos_manager.db")

        if os.path.exists(self.db_file):
            os.remove(self.db_file)

        initialize_database(db_path=self.db_file)
        self.conn = sqlite3.connect(self.db_file)

        self.mock_config_manager = MagicMock(spec=ConfigManager)
        self.mock_config_manager.get_stop_loss_pct.return_value = 0.02 # 2%
        self.mock_config_manager.get_take_profit_pct.return_value = 0.05 # 5%

    def tearDown(self):
        self.conn.close()
        if os.path.exists(self.test_dir):
            import shutil
            shutil.rmtree(self.test_dir)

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
        self._insert_pending_trade(1, 'LONG', 100.0)

        with patch('src.broker.position_manager.DB_FILE', self.db_file):
            check_and_update_trades(current_price=105.0, config_manager=self.mock_config_manager)

        mock_update_trade.assert_called_once_with(1, 'WIN')

    @patch('src.broker.position_manager.update_trade_outcome')
    def test_long_trade_hits_sl(self, mock_update_trade):
        """Test a LONG trade closes as a LOSS when SL is hit."""
        self._insert_pending_trade(1, 'LONG', 100.0)

        with patch('src.broker.position_manager.DB_FILE', self.db_file):
            check_and_update_trades(current_price=98.0, config_manager=self.mock_config_manager)

        mock_update_trade.assert_called_once_with(1, 'LOSS')

    @patch('src.broker.position_manager.update_trade_outcome')
    def test_short_trade_hits_tp(self, mock_update_trade):
        """Test a SHORT trade closes as a WIN when TP is hit."""
        self._insert_pending_trade(1, 'SHORT', 100.0)

        with patch('src.broker.position_manager.DB_FILE', self.db_file):
            check_and_update_trades(current_price=95.0, config_manager=self.mock_config_manager)

        mock_update_trade.assert_called_once_with(1, 'WIN')

    @patch('src.broker.position_manager.update_trade_outcome')
    def test_short_trade_hits_sl(self, mock_update_trade):
        """Test a SHORT trade closes as a LOSS when SL is hit."""
        self._insert_pending_trade(1, 'SHORT', 100.0)

        with patch('src.broker.position_manager.DB_FILE', self.db_file):
            check_and_update_trades(current_price=102.0, config_manager=self.mock_config_manager)

        mock_update_trade.assert_called_once_with(1, 'LOSS')

    @patch('src.broker.position_manager.update_trade_outcome')
    def test_no_update_if_no_target_hit(self, mock_update_trade):
        """Test no update happens if price is between SL and TP."""
        self._insert_pending_trade(1, 'LONG', 100.0)

        with patch('src.broker.position_manager.DB_FILE', self.db_file):
            check_and_update_trades(current_price=101.0, config_manager=self.mock_config_manager)

        mock_update_trade.assert_not_called()

if __name__ == '__main__':
    unittest.main()
