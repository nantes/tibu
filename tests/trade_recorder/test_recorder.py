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
        quantity = 0.001
        market_regime = 'Uptrend'

        record_trade('LONG', 'PENDING', entry_price, quantity, signals, market_regime, filepath=self.test_log_path)

        self.assertTrue(os.path.exists(self.test_log_path))

        with open(self.test_log_path, 'r') as f:
            reader = csv.reader(f)
            header = next(reader)
            row1 = next(reader)

            self.assertIn('market_regime', header)
            self.assertEqual(row1[5], market_regime)
            self.assertEqual(float(row1[3]), entry_price)
            self.assertEqual(float(row1[4]), quantity)

    def test_record_trade_appends_to_existing_file(self):
        """Test that data is correctly appended to an existing log file."""
        signals1 = ['BUY', 'BUY', 'NEUTRAL', 'BUY', 'NEUTRAL']
        record_trade('LONG', 'WIN', 10000.0, 0.001, signals1, 'Uptrend', filepath=self.test_log_path)

        signals2 = ['SELL', 'SELL', 'NEUTRAL', 'SELL', 'NEUTRAL']
        record_trade('SHORT', 'LOSS', 11000.0, 0.002, signals2, 'Downtrend', filepath=self.test_log_path)

        with open(self.test_log_path, 'r') as f:
            lines = f.readlines()

        self.assertEqual(len(lines), 3)
        self.assertIn('SHORT,LOSS,11000.0,0.002,Downtrend', lines[-1])

if __name__ == '__main__':
    unittest.main()
