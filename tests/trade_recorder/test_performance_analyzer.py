import unittest
import os
import sqlite3
import pandas as pd
from src.trade_recorder.performance_analyzer import analyze_performance
from src.database.manager import initialize_database

class TestPerformanceAnalyzer(unittest.TestCase):

    def setUp(self):
        """Set up a temporary database with sample trade data."""
        self.test_dir = "tests/temp_data"
        os.makedirs(self.test_dir, exist_ok=True)
        self.db_file = os.path.join(self.test_dir, "test_performance.db")

        if os.path.exists(self.db_file):
            os.remove(self.db_file)

        initialize_database(db_path=self.db_file)
        conn = sqlite3.connect(self.db_file)

        trades = [
            ('2023-01-01', 'LONG', 'WIN', 10000, 0.01, 'Uptrend', 1, 0, 1, 0, 1),
            ('2023-01-02', 'SHORT', 'LOSS', 11000, 0.01, 'Downtrend', -1, -1, -1, 0, 1),
            ('2023-01-03', 'LONG', 'WIN', 10500, 0.01, 'Uptrend', 1, 1, 0, 0, 1),
            ('2023-01-04', 'LONG', 'LOSS', 10600, 0.01, 'Uptrend', 1, 0, 0, 0, 1),
            ('2023-01-05', 'LONG', 'PENDING', 10700, 0.01, 'Sideways', 1, 0, 0, 0, 1)
        ]
        df = pd.DataFrame(trades, columns=['timestamp', 'decision', 'outcome', 'entry_price', 'quantity', 'market_regime', 'technical', 'sentiment', 'derivatives', 'onchain', 'volatility'])
        df.to_sql('trade_log', conn, if_exists='append', index=False)
        conn.close()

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

    def test_analyze_performance_with_data(self):
        """Test performance analysis with a populated database."""
        metrics = analyze_performance(db_file=self.db_file)

        # There are 4 closed trades (WIN/LOSS), so total_trades should be 4.
        # 2 are WINs, 2 are LOSSes, so win_rate should be 50.0
        self.assertEqual(metrics['total_trades'], 4)
        self.assertEqual(metrics['win_rate'], 50.0)

        layers = metrics['win_rate_by_layer']

        # Technical signal matches decision in all 4 closed trades. 2 were wins. Win rate = 50.0
        self.assertEqual(layers['technical']['trades'], 4)
        self.assertEqual(layers['technical']['win_rate'], 50.0)

        # Sentiment signal is non-zero for 2 trades. One was a win. Win rate = 50.0
        self.assertEqual(layers['sentiment']['trades'], 2)
        self.assertEqual(layers['sentiment']['win_rate'], 50.0)

        # Derivatives signal is non-zero for 2 trades. One was a win. Win rate = 50.0
        self.assertEqual(layers['derivatives']['trades'], 2)
        self.assertEqual(layers['derivatives']['win_rate'], 50.0)

    def test_analyze_performance_no_db(self):
        """Test behavior when the database does not exist."""
        metrics = analyze_performance(db_file="non_existent_file.db")
        self.assertEqual(metrics['total_trades'], 0)
        self.assertEqual(metrics['win_rate'], 0)

if __name__ == '__main__':
    unittest.main()
