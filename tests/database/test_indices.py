import pytest
import sqlite3
import os
from src.database.manager import initialize_database

def test_indices_creation():
    """Verifies that all expected indices are created in the database."""
    # Use in-memory DB for speed and isolation
    db_path = ":memory:"

    with sqlite3.connect(db_path) as conn:
        initialize_database(db_path=db_path, connection=conn)

        cursor = conn.cursor()

        # Query sqlite_master to find indices
        cursor.execute("SELECT name, tbl_name FROM sqlite_master WHERE type='index'")
        indices = cursor.fetchall()

        # Convert to a more checkable format: set of (index_name, table_name)
        existing_indices = {(name, tbl) for name, tbl in indices}

        expected_indices = {
            ('idx_trade_log_timestamp', 'trade_log'),
            ('idx_trade_log_session_id', 'trade_log'),
            ('idx_trade_log_outcome', 'trade_log'),
            ('idx_trade_log_regime', 'trade_log'),
            ('idx_trade_signatures_trade_id', 'trade_signatures'),
            ('idx_llm_logs_session_id', 'llm_analysis_logs'),
            ('idx_market_data_symbol_timestamp', 'market_data'),
        }

        for idx_name, tbl_name in expected_indices:
            assert (idx_name, tbl_name) in existing_indices, f"Index {idx_name} on {tbl_name} is missing!"

def test_query_performance_sanity():
    """Simple sanity check that queries work with indices."""
    db_path = ":memory:"
    with sqlite3.connect(db_path) as conn:
        initialize_database(db_path=db_path, connection=conn)
        cursor = conn.cursor()

        # Insert dummy data
        cursor.execute("INSERT INTO trade_log (timestamp, symbol, decision, outcome, session_id) VALUES (?, ?, ?, ?, ?)",
                       ("2023-01-01T12:00:00", "BTCUSDT", "LONG", "WIN", "sess_123"))

        # Test query using index on session_id
        cursor.execute("SELECT * FROM trade_log WHERE session_id = 'sess_123'")
        assert len(cursor.fetchall()) == 1

        # Test query using index on outcome
        cursor.execute("SELECT * FROM trade_log WHERE outcome = 'WIN'")
        assert len(cursor.fetchall()) == 1
