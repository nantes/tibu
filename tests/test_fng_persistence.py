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
        os.remove(DB_PATH)

    initialize_database(DB_PATH)
    yield DB_PATH

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

def test_fng_persistence(db_connection):
    # Mock Data
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)

    # 1. Mock Market Data (Hourly for 2 days)
    # We use timestamps that will parse correctly in save_timeseries_data
    timestamps = [
        datetime.combine(yesterday, datetime.min.time()), # Yesterday 00:00
        datetime.combine(yesterday, datetime.min.time()) + timedelta(hours=12), # Yesterday 12:00
        datetime.combine(today, datetime.min.time()), # Today 00:00
        datetime.combine(today, datetime.min.time()) + timedelta(hours=12) # Today 12:00
    ]

    ohlcv = []
    for ts in timestamps:
        ohlcv.append({
            'datetime': ts,
            'open': 100, 'high': 105, 'low': 95, 'close': 102, 'volume': 1000
        })

    data = {'ohlcv': ohlcv}

    # 2. Mock F&G History (Daily)
    # Yesterday: 20 (Extreme Fear), Today: 80 (Extreme Greed)
    # We use unix timestamps for F&G history as expected by the fetcher output
    fng_history = [
        {'timestamp': int(time.mktime(yesterday.timetuple())), 'value': 20},
        {'timestamp': int(time.mktime(today.timetuple())), 'value': 80}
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
