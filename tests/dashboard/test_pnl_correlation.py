import pytest
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import os
from unittest.mock import patch

# Mock DB file path
TEST_DB_FILE = "tests/dashboard/test_pnl.db"

@pytest.fixture
def mock_db():
    # Setup: Create a temporary DB with trade_log table
    if os.path.exists(TEST_DB_FILE):
        try:
            os.remove(TEST_DB_FILE)
        except Exception:
            pass

    conn = sqlite3.connect(TEST_DB_FILE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE trade_log (
            trade_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            outcome TEXT,
            pnl_percent REAL
        )
    """)

    # Insert sample data
    base_time = datetime.now()

    trades = [
        # Time, Outcome, PnL
        (base_time - timedelta(days=5), 'WIN', 0.05),
        (base_time - timedelta(days=4), 'LOSS', -0.02),
        (base_time - timedelta(days=3), 'WIN', 0.03),
        (base_time - timedelta(days=2), 'PENDING', None), # Should be ignored
        (base_time - timedelta(days=1), 'LOSS', None),    # Should default to -0.01
    ]

    for t, outcome, pnl in trades:
        cursor.execute(
            "INSERT INTO trade_log (timestamp, outcome, pnl_percent) VALUES (?, ?, ?)",
            (t.isoformat(), outcome, pnl)
        )

    conn.commit()
    conn.close()

    yield TEST_DB_FILE

    # Teardown
    import logging
    logging.shutdown()
    import time
    time.sleep(0.1)
    if os.path.exists(TEST_DB_FILE):
        try:
            os.remove(TEST_DB_FILE)
        except Exception:
            pass

@patch("src.dashboard.data.DB_FILE", TEST_DB_FILE)
def test_get_cumulative_pnl_history(mock_db):
    """
    Test that get_cumulative_pnl_history correctly calculates cumulative PnL
    and equity, filtering out non-closed trades and handling defaults.
    """
    from src.dashboard.data import get_cumulative_pnl_history

    df = get_cumulative_pnl_history()

    # 1. Verify structure
    assert not df.empty
    expected_cols = ['datetime', 'realized_pnl', 'cumulative_pnl', 'equity']
    for col in expected_cols:
        assert col in df.columns

    # 2. Verify row count
    # We inserted 5 trades. 1 is PENDING (ignored). So expected 4 rows.
    assert len(df) == 4

    # 3. Verify PnL logic
    # Row 0: WIN, 0.05. Cum: 0.05. Equity: 1.05
    # Row 1: LOSS, -0.02. Cum: 0.03. Equity: 1.05 * 0.98 = 1.029
    # Row 2: WIN, 0.03. Cum: 0.06. Equity: 1.029 * 1.03 = 1.05987
    # Row 3: LOSS, None -> -0.01. Cum: 0.05. Equity: 1.05987 * 0.99 = 1.0492713...

    realized_pnls = df['realized_pnl'].tolist()
    assert realized_pnls[0] == 0.05
    assert realized_pnls[1] == -0.02
    assert realized_pnls[2] == 0.03
    assert realized_pnls[3] == -0.01 # Default for LOSS

    cum_pnls = df['cumulative_pnl'].tolist()
    assert pytest.approx(cum_pnls[-1]) == 0.05

    equity = df['equity'].tolist()
    assert pytest.approx(equity[0]) == 1.05
    assert pytest.approx(equity[1]) == 1.029

    # 4. Verify sorting (by datetime)
    assert df['datetime'].is_monotonic_increasing