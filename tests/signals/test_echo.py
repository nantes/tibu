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
            signatures = [
                (1, 1, 'WIN',  1.0, 0.8, 0.0, 0.5, 1.0),   # Strong bull
                (2, 2, 'LOSS', -1.0, -0.7, -0.2, -0.6, 1.0), # Strong bear
                (3, 3, 'WIN',  0.5, 0.6, 0.7, 0.8, 1.0),   # Ambiguous Win
                (4, 4, 'LOSS', 0.5, 0.5, 0.8, 0.9, 1.0),   # Ambiguous Loss
                (5, 5, 'WIN', 0.0, 0.0, 0.0, 0.0, 0.0),    # Zero vector
            ]
            cursor.executemany("""
                INSERT INTO trade_signatures
                (signature_id, trade_id, outcome, technical_signal, sentiment_signal, derivatives_signal, onchain_signal, volatility_value)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, signatures)
            conn.commit()

    @classmethod
    def tearDownClass(cls):
        """Clean up the test database."""
        if os.path.exists(cls.test_dir):
            import shutil
            shutil.rmtree(cls.test_dir)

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
        current_signals = {'technical': 1.0, 'sentiment': 0.8, 'derivatives': 0.0, 'onchain': 0.5, 'volatility': 1.0}
        self.assertEqual(analyzer.generate_signal(current_signals), 1)

    def test_strong_bearish_echo(self):
        """Test a signal that strongly matches a historical LOSS."""
        analyzer = EchoAnalyzer(similarity_threshold=0.95, db_file=self.test_db)
        current_signals = {'technical': -1.0, 'sentiment': -0.7, 'derivatives': -0.2, 'onchain': -0.6, 'volatility': 1.0}
        self.assertEqual(analyzer.generate_signal(current_signals), -1)

    def test_no_echo_low_similarity(self):
        """Test a signal that does not match any history closely."""
        analyzer = EchoAnalyzer(similarity_threshold=0.95, db_file=self.test_db)
        current_signals = {'technical': 0.1, 'sentiment': -0.2, 'derivatives': 0.3, 'onchain': -0.4, 'volatility': 0.5}
        self.assertEqual(analyzer.generate_signal(current_signals), 0)

    def test_ambiguous_echo(self):
        """Test a signal that matches both a WIN and a LOSS, resulting in a neutral signal."""
        analyzer = EchoAnalyzer(similarity_threshold=0.95, db_file=self.test_db)
        # This signal is crafted to be very similar to both record 3 (WIN) and 4 (LOSS)
        current_signals = {'technical': 0.5, 'sentiment': 0.55, 'derivatives': 0.75, 'onchain': 0.85, 'volatility': 1.0}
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
        current_signals = {'technical': 1.0, 'sentiment': 1.0, 'derivatives': 1.0, 'onchain': 1.0, 'volatility': 1.0}
        self.assertEqual(analyzer.generate_signal(current_signals), 0)

    def test_cosine_similarity_logic(self):
        """Test the cosine similarity calculation directly."""
        analyzer = EchoAnalyzer(similarity_threshold=0.8, db_file=self.test_db)
        vec1 = np.array([1, 1, 1, 1])
        vec2 = np.array([1, 1, 1, 1])
        vec3 = np.array([-1, -1, -1, -1])
        vec4 = np.array([1, 0, 0, 0])
        vec5 = np.array([0, 0, 0, 0])

        self.assertAlmostEqual(analyzer._cosine_similarity(vec1, vec2), 1.0)
        self.assertAlmostEqual(analyzer._cosine_similarity(vec1, vec3), -1.0)
        self.assertAlmostEqual(analyzer._cosine_similarity(vec1, vec4), 0.5)
        self.assertAlmostEqual(analyzer._cosine_similarity(vec1, vec5), 0.0)

if __name__ == '__main__':
    unittest.main()
