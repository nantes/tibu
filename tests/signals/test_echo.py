import unittest
import sqlite3
import os
import numpy as np
from src.signals.echo import EchoAnalyzer
from src.database.manager import initialize_database

class TestEchoAnalyzer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Set up a temporary database for testing."""
        cls.test_dir = 'tests/temp_data'
        os.makedirs(cls.test_dir, exist_ok=True)
        cls.test_db = os.path.join(cls.test_dir, 'test_echo_lair.db')

        if os.path.exists(cls.test_db):
            os.remove(cls.test_db)

        initialize_database(db_path=cls.test_db)

        # Populate with test data
        with sqlite3.connect(cls.test_db) as conn:
            cursor = conn.cursor()

            # Insert into trade_log first to satisfy Foreign Keys (though SQLite enforces valid SQL, enforcement depends on PRAGMA)
            # trade_id, timestamp, symbol, decision, outcome, entry_price, quantity, market_regime
            trades = [
                (1, '2024-01-01', 'BTC', 'LONG', 'WIN', 50000, 0.1, 'Uptrend'),
                (2, '2024-01-02', 'BTC', 'SHORT', 'LOSS', 40000, 0.1, 'Downtrend'),
                (3, '2024-01-03', 'BTC', 'LONG', 'WIN', 50000, 0.1, 'Sideways'),
                (4, '2024-01-04', 'BTC', 'LONG', 'LOSS', 50000, 0.1, 'Sideways'),
                (5, '2024-01-05', 'BTC', 'LONG', 'WIN', 50000, 0.1, 'Uptrend'),
                # Trades for Context-Aware Test (Identical signals, different regimes)
                (6, '2024-01-06', 'BTC', 'LONG', 'WIN', 60000, 0.1, 'Uptrend'),
                (7, '2024-01-07', 'BTC', 'SHORT', 'LOSS', 60000, 0.1, 'Downtrend'),
            ]
            cursor.executemany("""
                INSERT INTO trade_log (trade_id, timestamp, symbol, decision, outcome, entry_price, quantity, market_regime)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, trades)

            signatures = [
                (1, 1, 'WIN',  1.0, 0.8, 0.0, 0.5, 1.0, 0.0),   # Strong bull
                (2, 2, 'LOSS', -1.0, -0.7, -0.2, -0.6, 1.0, 0.0), # Strong bear
                (3, 3, 'WIN',  0.5, 0.6, 0.7, 0.8, 1.0, 0.0),   # Ambiguous Win
                (4, 4, 'LOSS', 0.5, 0.5, 0.8, 0.9, 1.0, 0.0),   # Ambiguous Loss
                (5, 5, 'WIN', 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),    # Zero vector
                # Context Aware Signatures (Vectors are identical for 6 and 7)
                (6, 6, 'WIN',  0.9, 0.9, 0.9, 0.9, 1.0, 0.0),   # Bullish context (Uptrend) -> WIN
                (7, 7, 'LOSS', 0.9, 0.9, 0.9, 0.9, 1.0, 0.0),   # Bearish context (Downtrend) -> LOSS
            ]
            cursor.executemany("""
                INSERT INTO trade_signatures
                (signature_id, trade_id, outcome, technical_signal, sentiment_signal, derivatives_signal, onchain_signal, volatility_value, whale_alert_signal)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, signatures)
            conn.commit()

    @classmethod
    def tearDownClass(cls):
        """Clean up the test database."""
        import logging
        import time
        import shutil
        logging.shutdown()
        time.sleep(0.1)
        if os.path.exists(cls.test_dir):
            try:
                shutil.rmtree(cls.test_dir)
            except Exception:
                pass

    def test_initialization(self):
        """Test the analyzer initializes correctly."""
        analyzer = EchoAnalyzer(similarity_threshold=0.8, db_file=self.test_db)
        self.assertEqual(analyzer.similarity_threshold, 0.8)
        self.assertGreater(len(analyzer.historical_signatures_df), 0) # Cache should be primed
        with self.assertRaises(ValueError):
            EchoAnalyzer(similarity_threshold=1.1)
        with self.assertRaises(ValueError):
            EchoAnalyzer(similarity_threshold=0)

    def test_strong_bullish_echo(self):
        """Test a signal that strongly matches a historical WIN."""
        analyzer = EchoAnalyzer(similarity_threshold=0.95, db_file=self.test_db)
        current_signals = {'technical': 1.0, 'sentiment': 0.8, 'derivatives': 0.0, 'onchain': 0.5, 'volatility': 1.0, 'whale_alert': 0.0}
        self.assertEqual(analyzer.generate_signal(current_signals), 1)

    def test_strong_bearish_echo(self):
        """Test a signal that strongly matches a historical LOSS."""
        analyzer = EchoAnalyzer(similarity_threshold=0.95, db_file=self.test_db)
        current_signals = {'technical': -1.0, 'sentiment': -0.7, 'derivatives': -0.2, 'onchain': -0.6, 'volatility': 1.0, 'whale_alert': 0.0}
        self.assertEqual(analyzer.generate_signal(current_signals), -1)

    def test_no_echo_low_similarity(self):
        """Test a signal that does not match any history closely."""
        analyzer = EchoAnalyzer(similarity_threshold=0.95, db_file=self.test_db)
        current_signals = {'technical': 0.1, 'sentiment': -0.2, 'derivatives': 0.3, 'onchain': -0.4, 'volatility': 0.5, 'whale_alert': 0.0}
        self.assertEqual(analyzer.generate_signal(current_signals), 0)

    def test_ambiguous_echo(self):
        """Test a signal that matches both a WIN and a LOSS, resulting in a neutral signal."""
        analyzer = EchoAnalyzer(similarity_threshold=0.95, db_file=self.test_db)
        # This signal is crafted to be very similar to both record 3 (WIN) and 4 (LOSS)
        current_signals = {'technical': 0.5, 'sentiment': 0.55, 'derivatives': 0.75, 'onchain': 0.85, 'volatility': 1.0, 'whale_alert': 0.0}
        self.assertEqual(analyzer.generate_signal(current_signals), 0) # 1 + (-1) = 0

    def test_no_historical_data(self):
        """Test behavior when the trade_signatures table is empty."""
        empty_db_path = os.path.join(self.test_dir, 'empty_test_lair.db')
        if os.path.exists(empty_db_path):
            os.remove(empty_db_path)

        initialize_database(db_path=empty_db_path)

        # Test: analyzer should have an empty cache and return 0
        analyzer = EchoAnalyzer(similarity_threshold=0.8, db_file=empty_db_path)
        self.assertTrue(analyzer.historical_signatures_df.empty)
        current_signals = {'technical': 1.0, 'sentiment': 1.0, 'derivatives': 1.0, 'onchain': 1.0, 'volatility': 1.0, 'whale_alert': 0.0}
        self.assertEqual(analyzer.generate_signal(current_signals), 0)

    def test_context_aware_echo(self):
        """
        Test that the echo analyzer correctly filters memories by regime.
        Records 6 and 7 have identical signals but different regimes/outcomes.
        """
        analyzer = EchoAnalyzer(similarity_threshold=0.95, db_file=self.test_db)
        current_signals = {'technical': 0.9, 'sentiment': 0.9, 'derivatives': 0.9, 'onchain': 0.9, 'volatility': 1.0, 'whale_alert': 0.0}

        # Case 1: Uptrend. Should match Record 6 (WIN)
        signal_uptrend = analyzer.generate_signal(current_signals, regime='Uptrend')
        self.assertEqual(signal_uptrend, 1, "Should identify bullish echo in Uptrend regime")

        # Case 2: Downtrend. Should match Record 7 (LOSS)
        signal_downtrend = analyzer.generate_signal(current_signals, regime='Downtrend')
        self.assertEqual(signal_downtrend, -1, "Should identify bearish echo in Downtrend regime")

        # Case 3: Sideways. Should match neither (assuming strict filtering) or both (if fallback)?
        # Ideally, if we filter by Sideways, we find NO match because 6 is Uptrend and 7 is Downtrend.
        signal_sideways = analyzer.generate_signal(current_signals, regime='Sideways')
        self.assertEqual(signal_sideways, 0, "Should find no echo in Sideways regime")

if __name__ == '__main__':
    unittest.main()
