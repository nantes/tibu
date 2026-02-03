import pytest
import pandas as pd
import sqlite3
import os
import time
from datetime import datetime, timedelta
from src.database.manager import initialize_database, save_timeseries_data

DB_PATH = "tests/test_fng.db"

@pytest.fixture
def db_connection():
    if os.path.exists(DB_PATH):
        try:
            os.remove(DB_PATH)
        except Exception:
            pass

    initialize_database(DB_PATH)
    yield DB_PATH

    import logging
    logging.shutdown()
    time.sleep(0.1)
    if os.path.exists(DB_PATH):
        try:
            os.remove(DB_PATH)
        except Exception:
            pass

def test_fng_persistence(db_connection):
    # Mock Data (Always using UTC for consistency)
    from datetime import timezone
    today_dt = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday_dt = today_dt - timedelta(days=1)
    
    today = today_dt.date()
    yesterday = yesterday_dt.date()

    # 1. Mock Market Data (Hourly for 2 days)
    timestamps = [
        today_dt - timedelta(days=1), # Yesterday 00:00
        today_dt - timedelta(days=1, hours=-12), # Yesterday 12:00
        today_dt, # Today 00:00
        today_dt + timedelta(hours=12) # Today 12:00
    ]

    ohlcv = []
    for ts in timestamps:
        ohlcv.append({
            'datetime': ts,
            'open': 100, 'high': 105, 'low': 95, 'close': 102, 'volume': 1000
        })

    data = {'ohlcv': ohlcv}

    # 2. Mock F&G History (Daily)
    # We use explicit UTC unix timestamps
    fng_history = [
        {'timestamp': int(yesterday_dt.timestamp()), 'value': 20},
        {'timestamp': int(today_dt.timestamp()), 'value': 80}
    ]

    # 3. Save
    save_timeseries_data("BTCUSDT", data, 0.5, fear_greed_history=fng_history, db_file=DB_PATH)

    # 4. Verify
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query("SELECT timestamp, fear_greed_index FROM market_data ORDER BY timestamp", conn)

    print("\nResulting DataFrame from DB:")
    print(df)

    assert len(df) == 4, "Should have 4 rows in DB"

    # Check Yesterday's rows (first 2)
    # Note: SQLite stores REAL, so we compare with float
    assert df.iloc[0]['fear_greed_index'] == 20.0, f"Expected 20.0, got {df.iloc[0]['fear_greed_index']}"
    assert df.iloc[1]['fear_greed_index'] == 20.0, f"Expected 20.0, got {df.iloc[1]['fear_greed_index']}"

    # Check Today's rows (last 2)
    assert df.iloc[2]['fear_greed_index'] == 80.0, f"Expected 80.0, got {df.iloc[2]['fear_greed_index']}"
    assert df.iloc[3]['fear_greed_index'] == 80.0, f"Expected 80.0, got {df.iloc[3]['fear_greed_index']}"
