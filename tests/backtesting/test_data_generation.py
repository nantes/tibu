import unittest
import os
import shutil
import sqlite3
import pandas as pd
from unittest.mock import patch
from src.backtesting.engine import BacktestEngine
from src.database.manager import initialize_database
from src.config.manager import ConfigManager

class TestDataGeneration(unittest.TestCase):
    def setUp(self):
        self.data_dir = "test_gen_data"
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

        self.db_path = os.path.join(self.data_dir, "source.db")
        self.csv_path = os.path.join(self.data_dir, "generated.csv")
        self.backtest_db = os.path.join(self.data_dir, "backtest.db")

        # Initialize source DB
        initialize_database(self.db_path)

        # Insert mock market data with fear_greed_index
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Timestamp 1000, 2000
            cursor.execute("""
                INSERT OR IGNORE INTO market_data (timestamp, symbol, close, fear_greed_index)
                VALUES
                (1000, 'BTCUSDT', 50000, 25),
                (2000, 'BTCUSDT', 51000, 75)
            """)
            conn.commit()
            conn.commit()

    def tearDown(self):
        import logging
        import time
        logging.shutdown()
        time.sleep(0.1)
        if os.path.exists(self.data_dir):
            try:
                shutil.rmtree(self.data_dir)
            except PermissionError:
                time.sleep(0.5)
                try:
                    shutil.rmtree(self.data_dir)
                except Exception:
                    pass

    def test_generate_from_db(self):
        # We patch the methods of ConfigManager class so that any instance (including the singleton) uses them.
        with patch.object(ConfigManager, 'get_database_path', return_value=self.db_path), \
             patch.object(ConfigManager, 'get_target_slug', return_value="bitcoin"), \
             patch.object(ConfigManager, 'get_mexc_symbol', return_value="BTCUSDT"), \
             patch.object(ConfigManager, 'get_sentiment_fusion_weights', return_value={"santiment": 0.5, "vader": 0.5}):

            # Run Engine (it should trigger _generate_data_from_db because csv_path doesn't exist)
            engine = BacktestEngine(data_path=self.csv_path, db_path=self.backtest_db)

            # Verify CSV content
            self.assertTrue(os.path.exists(self.csv_path))
            df = pd.read_csv(self.csv_path)

            print("\nGenerated CSV Columns:", df.columns)
            print("First row:", df.iloc[0])

            self.assertIn("fear_greed", df.columns)
            self.assertEqual(df.iloc[0]['fear_greed'], 25.0)
            self.assertEqual(df.iloc[1]['fear_greed'], 75.0)

if __name__ == '__main__':
    unittest.main()
