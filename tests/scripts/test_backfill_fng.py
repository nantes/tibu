import pytest
import sqlite3
import os
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
from src.scripts.backfill_fng import backfill_fng

@pytest.fixture
def temp_db(tmp_path):
    db_path = tmp_path / "test_tiburon.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE market_data (
            timestamp INTEGER,
            symbol TEXT,
            fear_greed_index REAL,
            PRIMARY KEY (timestamp, symbol)
        )
    """)
    conn.commit()
    conn.close()
    return str(db_path)

def test_backfill_fng_success(temp_db):
    # Setup dates
    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)

    # Create timestamps (noon UTC to avoid edge cases)
    ts_today = int(datetime(today.year, today.month, today.day, 12, 0, 0, tzinfo=timezone.utc).timestamp())
    ts_yesterday = int(datetime(yesterday.year, yesterday.month, yesterday.day, 12, 0, 0, tzinfo=timezone.utc).timestamp())

    # Insert rows with NULL fear_greed_index
    conn = sqlite3.connect(temp_db)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO market_data (timestamp, symbol, fear_greed_index) VALUES (?, ?, ?)", (ts_today, "BTCUSDT", None))
    cursor.execute("INSERT INTO market_data (timestamp, symbol, fear_greed_index) VALUES (?, ?, ?)", (ts_yesterday, "BTCUSDT", None))
    conn.commit()
    conn.close()

    # Mock F&G history (using same timestamps for simplicity, as they map to same dates)
    mock_history = [
        {'timestamp': ts_today, 'value': 50},
        {'timestamp': ts_yesterday, 'value': 40}
    ]

    with patch('src.scripts.backfill_fng.get_fear_and_greed_history', return_value=mock_history):
        backfill_fng(db_path=temp_db)

    # Verify
    conn = sqlite3.connect(temp_db)
    cursor = conn.cursor()

    cursor.execute("SELECT fear_greed_index FROM market_data WHERE timestamp=?", (ts_today,))
    row_today = cursor.fetchone()
    assert row_today is not None
    assert row_today[0] == 50.0

    cursor.execute("SELECT fear_greed_index FROM market_data WHERE timestamp=?", (ts_yesterday,))
    row_yesterday = cursor.fetchone()
    assert row_yesterday is not None
    assert row_yesterday[0] == 40.0

    conn.close()

def test_backfill_fng_dry_run(temp_db):
    ts_now = int(datetime.now(timezone.utc).timestamp())

    conn = sqlite3.connect(temp_db)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO market_data (timestamp, symbol, fear_greed_index) VALUES (?, ?, ?)", (ts_now, "ETHUSDT", None))
    conn.commit()
    conn.close()

    mock_history = [{'timestamp': ts_now, 'value': 75}]

    with patch('src.scripts.backfill_fng.get_fear_and_greed_history', return_value=mock_history):
        backfill_fng(db_path=temp_db, dry_run=True)

    # Verify NO change
    conn = sqlite3.connect(temp_db)
    cursor = conn.cursor()
    cursor.execute("SELECT fear_greed_index FROM market_data WHERE timestamp=?", (ts_now,))
    assert cursor.fetchone()[0] is None
    conn.close()

def test_backfill_fng_no_history(temp_db):
    with patch('src.scripts.backfill_fng.get_fear_and_greed_history', return_value=[]):
        backfill_fng(db_path=temp_db)
    # Should just return without error
    assert True
