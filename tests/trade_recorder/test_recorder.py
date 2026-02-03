import unittest
import os
import sqlite3
from src.trade_recorder.recorder import record_trade, update_trade_outcome
from src.database.manager import initialize_database

class TestTradeRecorder(unittest.TestCase):

    def setUp(self):
        """Set up a temporary database for testing."""
        self.test_dir = "tests/temp_data"
        os.makedirs(self.test_dir, exist_ok=True)
        self.db_file = os.path.join(self.test_dir, "test_recorder.db")
        # Ensure the old DB file is gone before starting
        if os.path.exists(self.db_file):
            os.remove(self.db_file)

        # Create a fresh database and tables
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

    def test_record_trade_writes_to_db(self):
        """Test that record_trade correctly writes a new trade to the database."""
        signals_dict = {
            'technical': 1, 'sentiment': -1, 'derivatives': 0, 'onchain': 1, 'volatility': 0
        }

        trade_id = record_trade(
            decision='LONG',
            outcome='PENDING',
            entry_price=50000.0,
            quantity=0.1,
            signals_dict=signals_dict,
            market_regime='Uptrend',
            db_file=self.db_file
        )

        self.assertGreater(trade_id, 0)

        # Verify the data in the database
        conn = sqlite3.connect(self.db_file)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM trade_log WHERE trade_id = ?", (trade_id,))
            row = cursor.fetchone()

            self.assertIsNotNone(row)
            self.assertEqual(row['decision'], 'LONG')
            self.assertEqual(row['outcome'], 'PENDING')
            self.assertEqual(row['entry_price'], 50000.0)
            self.assertEqual(row['market_regime'], 'Uptrend')
            self.assertEqual(row['technical'], 1)
            self.assertEqual(row['sentiment'], -1)
        finally:
            conn.close()

    def test_update_trade_outcome_updates_db_and_creates_signature(self):
        """Test that update_trade_outcome updates the log and creates a signature."""
        signals_dict = {
            'technical': 1, 'sentiment': 1, 'derivatives': 1, 'onchain': 1, 'volatility': 0.5
        }

        # 1. Record a pending trade first
        trade_id = record_trade('LONG', 'PENDING', 51000.0, 0.2, signals_dict, 'Uptrend', db_file=self.db_file)

        # 2. Update the outcome of that trade
        update_trade_outcome(trade_id, 'WIN', db_file=self.db_file)

        # 3. Verify the changes in the database
        conn = sqlite3.connect(self.db_file)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Check that the original log was updated
            cursor.execute("SELECT outcome FROM trade_log WHERE trade_id = ?", (trade_id,))
            log_row = cursor.fetchone()
            self.assertEqual(log_row['outcome'], 'WIN')

            # Check that a signature was created
            cursor.execute("SELECT * FROM trade_signatures WHERE trade_id = ?", (trade_id,))
            sig_row = cursor.fetchone()
            self.assertIsNotNone(sig_row)
            self.assertEqual(sig_row['outcome'], 'WIN')
            self.assertEqual(sig_row['technical_signal'], 1)
            self.assertEqual(sig_row['volatility_value'], 0.5)
        finally:
            conn.close()

if __name__ == '__main__':
    unittest.main()
