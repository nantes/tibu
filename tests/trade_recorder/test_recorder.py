import unittest
import os
import csv
import shutil
from src.trade_recorder.recorder import record_trade

class TestTradeRecorder(unittest.TestCase):

    def setUp(self):
        self.test_dir = 'tests/temp_test_data'
        os.makedirs(self.test_dir, exist_ok=True)
        self.test_log_path = os.path.join(self.test_dir, 'test_log.csv')

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_record_trade_creates_header_and_writes_data(self):
        """Test that the log file is created with a header and the first row."""
        signals = ['BUY', 'BUY', 'NEUTRAL', 'SELL', 'NEUTRAL']
        entry_price = 10000.0
        # Pass the test file path and new arguments directly to the function
        record_trade('EXECUTE_LONG', 'PENDING', entry_price, signals, filepath=self.test_log_path)

        self.assertTrue(os.path.exists(self.test_log_path))

        with open(self.test_log_path, 'r') as f:
            reader = csv.reader(f)
            header = next(reader)
            row1 = next(reader)

            self.assertIn('entry_price', header)
            self.assertEqual(row1[1], 'EXECUTE_LONG')
            self.assertEqual(row1[2], 'PENDING')
            self.assertEqual(float(row1[3]), entry_price)

    def test_record_trade_appends_to_existing_file(self):
        """Test that data is correctly appended to an existing log file."""
        # First record
        signals1 = ['BUY', 'BUY', 'NEUTRAL', 'BUY', 'NEUTRAL']
        record_trade('EXECUTE_LONG', 'WIN', 10000.0, signals1, filepath=self.test_log_path)

        # Second record
        signals2 = ['SELL', 'SELL', 'NEUTRAL', 'SELL', 'NEUTRAL']
        record_trade('EXECUTE_SHORT', 'LOSS', 11000.0, signals2, filepath=self.test_log_path)

        with open(self.test_log_path, 'r') as f:
            lines = f.readlines()

        self.assertEqual(len(lines), 3)
        self.assertIn('EXECUTE_SHORT,LOSS,11000.0', lines[-1])

if __name__ == '__main__':
    unittest.main()
