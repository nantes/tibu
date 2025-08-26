import unittest
import sqlite3
from src.database.manager import initialize_database

class TestDatabaseManager(unittest.TestCase):

    def setUp(self):
        """Create an in-memory database connection for each test."""
        self.conn = sqlite3.connect(":memory:")

    def tearDown(self):
        """Close the database connection after each test."""
        self.conn.close()

    def test_initialize_database_creates_tables(self):
        """
        Test that initialize_database creates all required tables using a shared connection.
        """
        # Call the function to initialize the database using the shared connection
        initialize_database(connection=self.conn)

        # Use the shared connection to verify the schema
        cursor = self.conn.cursor()

        # List of tables that should be created
        expected_tables = ["market_data", "trade_log", "trade_signatures"]

        for table_name in expected_tables:
            with self.subTest(table=table_name):
                cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}'")
                result = cursor.fetchone()
                self.assertIsNotNone(result, f"Table '{table_name}' was not created.")
                self.assertEqual(result[0], table_name)

if __name__ == '__main__':
    unittest.main()
