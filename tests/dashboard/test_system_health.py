import pytest
import os
import pandas as pd
import time
from src.database.manager import initialize_database, save_system_metrics
import src.database.manager
import src.dashboard.data

TEST_DB = "data/test_system_health.db"

@pytest.fixture
def setup_test_db():
    # Setup
    import logging
    import time
    logging.shutdown()
    time.sleep(0.1)
    if os.path.exists(TEST_DB):
        try:
            os.remove(TEST_DB)
        except Exception:
            pass

    initialize_database(TEST_DB)

    # Patch DB_FILE
    # We need to patch it in dashboard.data because it imports it directly
    orig_dashboard_db = src.dashboard.data.DB_FILE
    src.dashboard.data.DB_FILE = TEST_DB

    yield TEST_DB

    # Teardown
    src.dashboard.data.DB_FILE = orig_dashboard_db
    import logging
    logging.shutdown()
    import time
    time.sleep(0.1)
    if os.path.exists(TEST_DB):
        try:
            os.remove(TEST_DB)
        except Exception:
            pass

def test_save_and_get_system_metrics(setup_test_db):
    db_file = setup_test_db

    # 1. Save some metrics
    # Note: save_system_metrics uses DB_FILE default from manager, OR passed arg.
    # We pass the arg to be safe/explicit.
    save_system_metrics(10.5, 512.0, "Test Context 1", 1.23, db_file=db_file)
    time.sleep(1.1) # Ensure timestamp diff
    save_system_metrics(20.0, 520.0, "Test Context 2", 2.34, db_file=db_file)

    # 2. Retrieve them using dashboard data function
    # This uses src.dashboard.data.get_connection which uses src.dashboard.data.DB_FILE (patched)
    df = src.dashboard.data.get_system_metrics(limit=10)

    # 3. Verify
    assert not df.empty
    assert len(df) == 2
    assert "cpu_percent" in df.columns
    assert "memory_mb" in df.columns
    assert "context" in df.columns
    assert "execution_time" in df.columns
    assert "datetime" in df.columns

    # Check values (sorted by datetime asc)
    row1 = df.iloc[0]
    row2 = df.iloc[1]

    assert row1['context'] == "Test Context 1"
    assert row2['context'] == "Test Context 2"

    assert row1['cpu_percent'] == 10.5
    assert row2['execution_time'] == 2.34

def test_get_metrics_empty(setup_test_db):
    df = src.dashboard.data.get_system_metrics()
    assert df.empty
