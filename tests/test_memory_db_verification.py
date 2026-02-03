import pytest
import sqlite3
import os
import time
from src.database.manager import initialize_database, save_neural_memory, get_recent_neural_memories

DB_FILE = "test_memory_verification.db"

def teardown_module(module):
    import logging
    logging.shutdown()
    import time
    time.sleep(0.1)
    if os.path.exists(DB_FILE):
        try:
            os.remove(DB_FILE)
        except Exception:
            pass

def test_neural_memory_schema_and_logic():
    initialize_database(DB_FILE)

    # Check schema
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        # Clean table for deterministic test
        cursor.execute("DELETE FROM neural_memory")
        conn.commit()
        
        cursor.execute("PRAGMA table_info(neural_memory)")
        columns = [row[1] for row in cursor.fetchall()]
        assert "is_pinned" in columns

    # Test logic
    save_neural_memory("Pinned Memory", is_pinned=True, db_file=DB_FILE)
    time.sleep(1.1)
    save_neural_memory("Recent Memory 1", is_pinned=False, db_file=DB_FILE)
    time.sleep(1.1)
    save_neural_memory("Recent Memory 2", is_pinned=False, db_file=DB_FILE)

    memories = get_recent_neural_memories(limit=1, db_file=DB_FILE)

    # Should get Pinned + 1 Recent
    assert len(memories) == 2

    contents = [m['content'] for m in memories]
    assert "Pinned Memory" in contents
    assert "Recent Memory 2" in contents # Newest unpinned
    assert "Recent Memory 1" not in contents # Older unpinned, limited out
