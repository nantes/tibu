import os
import sqlite3
import pytest
from src.database.manager import initialize_database, save_neural_memory, get_recent_neural_memories

DB_FILE = "test_memory_verification.db"

def teardown_module(module):
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)

def test_neural_memory_schema_and_logic():
    initialize_database(DB_FILE)

    # Check schema
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(neural_memory)")
        columns = [row[1] for row in cursor.fetchall()]
        assert "is_pinned" in columns

    # Test logic
    save_neural_memory("Pinned Memory", is_pinned=True, db_file=DB_FILE)
    save_neural_memory("Recent Memory 1", is_pinned=False, db_file=DB_FILE)
    save_neural_memory("Recent Memory 2", is_pinned=False, db_file=DB_FILE)

    memories = get_recent_neural_memories(limit=1, db_file=DB_FILE)

    # Should get Pinned + 1 Recent
    assert len(memories) == 2

    contents = [m['content'] for m in memories]
    assert "Pinned Memory" in contents
    assert "Recent Memory 2" in contents # Newest unpinned
    assert "Recent Memory 1" not in contents # Older unpinned, limited out
