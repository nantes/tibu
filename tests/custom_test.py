import unittest
import os
import sqlite3
from src.trade_recorder.recorder import record_trade, update_trade_outcome
from src.database.manager import initialize_database

class TestTradeRecorderWithNewSignals(unittest.TestCase):

    def setUp(self):
        """Set up a temporary database for testing."""
        self.test_dir = "tests/temp_data"
        os.makedirs(self.test_dir, exist_ok=True)
        self.db_file = os.path.join(self.test_dir, "test_recorder_new_signals.db")
        if os.path.exists(self.db_file):
            os.remove(self.db_file)
        initialize_database(db_path=self.db_file)

    def tearDown(self):
        """Remove the temporary database directory."""
        import logging
        import time
        import shutil
        logging.shutdown()
        time.sleep(0.1)
        if os.path.exists(self.test_dir):
            try:
                shutil.rmtree(self.test_dir)
            except Exception:
                pass

    def test_database_schema_has_new_columns(self):
        """Verify that the trade_log and trade_signatures tables have the new columns."""
        conn = sqlite3.connect(self.db_file)
        try:
            cursor = conn.cursor()

            # Check trade_log
            cursor.execute("PRAGMA table_info(trade_log)")
            columns = [row[1] for row in cursor.fetchall()]
            self.assertIn("microstructure", columns)
            self.assertIn("fear_greed", columns)

            # Check trade_signatures
            cursor.execute("PRAGMA table_info(trade_signatures)")
            columns = [row[1] for row in cursor.fetchall()]
            self.assertIn("microstructure_signal", columns)
            self.assertIn("fear_greed_signal", columns)
        finally:
            conn.close()

    def test_record_trade_with_signal_dict(self):
        """Test that record_trade correctly writes a new trade using a dictionary of signals."""
        signals_dict = {
            'technical': 1,
            'sentiment': -1,
            'derivatives': 0,
            'onchain': 1,
            'volatility': 0.5,
            'microstructure': 0.8,
            'fear_greed': -0.2
        }

        trade_id = record_trade(
            decision='SHORT',
            outcome='PENDING',
            entry_price=60000.0,
            quantity=0.05,
            signals_dict=signals_dict,
            market_regime='Downtrend',
            db_file=self.db_file
        )

        self.assertGreater(trade_id, 0)

        conn = sqlite3.connect(self.db_file)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM trade_log WHERE trade_id = ?", (trade_id,))
            row = cursor.fetchone()

            self.assertIsNotNone(row)
            self.assertEqual(row['decision'], 'SHORT')
            self.assertEqual(row['microstructure'], 0.8)
            self.assertEqual(row['fear_greed'], -0.2)
        finally:
            conn.close()

    def test_update_trade_outcome_with_new_signals(self):
        """Test that update_trade_outcome creates a signature with the new signals."""
        signals_dict = {
            'technical': -1,
            'sentiment': 1,
            'derivatives': 1,
            'onchain': -1,
            'volatility': 0.3,
            'microstructure': -0.7,
            'fear_greed': 0.9
        }

        trade_id = record_trade(
            'LONG', 'PENDING', 61000.0, 0.1, signals_dict, 'Uptrend', db_file=self.db_file
        )

        update_trade_outcome(trade_id, 'WIN', db_file=self.db_file)

        conn = sqlite3.connect(self.db_file)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("SELECT * FROM trade_signatures WHERE trade_id = ?", (trade_id,))
            sig_row = cursor.fetchone()

            self.assertIsNotNone(sig_row)
            self.assertEqual(sig_row['outcome'], 'WIN')
            self.assertEqual(sig_row['microstructure_signal'], -0.7)
            self.assertEqual(sig_row['fear_greed_signal'], 0.9)
        finally:
            conn.close()

if __name__ == '__main__':
    unittest.main()
