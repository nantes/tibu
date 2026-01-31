import sqlite3
import logging
import sys
import os
from datetime import datetime, timezone, date

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from src.fear_greed.fetcher import get_fear_and_greed_history
from src.config.logger import setup_logger

# Setup logging
setup_logger()
logger = logging.getLogger("backfill_fng")

def backfill_fng(db_path: str = "data/tiburon_lair.db", dry_run: bool = False):
    """
    Backfills missing Fear & Greed Index values in the market_data table.
    """
    logger.info(f"Starting Fear & Greed Backfill (DB: {db_path}, Dry Run: {dry_run})")

    if not os.path.exists(db_path):
        logger.error(f"Database file not found: {db_path}")
        return

    # 1. Fetch F&G History
    logger.info("Fetching Fear & Greed Index history...")
    history = get_fear_and_greed_history(limit=0) # 0 = all
    if not history:
        logger.warning("No Fear & Greed history fetched. Aborting.")
        return

    # Create a lookup map: Date (YYYY-MM-DD) -> Value
    fng_map = {}
    for item in history:
        ts = item.get('timestamp')
        val = item.get('value')
        if ts and val is not None:
            # F&G timestamps are usually daily. We normalize to UTC date.
            dt = datetime.fromtimestamp(ts, tz=timezone.utc).date()
            fng_map[dt] = val

    logger.info(f"Loaded {len(fng_map)} historical F&G data points.")

    # 2. Connect to DB and find NULLs
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Verify table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='market_data'")
        if not cursor.fetchone():
            logger.error("Table 'market_data' does not exist.")
            return

        cursor.execute("SELECT timestamp, symbol FROM market_data WHERE fear_greed_index IS NULL")
        rows = cursor.fetchall()
        logger.info(f"Found {len(rows)} rows with missing Fear & Greed Index.")

        if not rows:
            logger.info("Nothing to backfill.")
            return

        updates = []
        for row in rows:
            ts, symbol = row
            # Convert row timestamp to date
            row_dt = datetime.fromtimestamp(ts, tz=timezone.utc).date()

            # Lookup F&G value
            # Since F&G is one value per day, we just use the date.
            # Note: F&G usually updates at 00:00 UTC.
            # Ideally we match the exact day.

            fng_val = fng_map.get(row_dt)

            if fng_val is not None:
                updates.append((fng_val, ts, symbol))

        logger.info(f"Matched {len(updates)} rows with historical F&G data.")

        if not updates:
            logger.warning("No matching historical data found for the missing rows.")
            return

        if dry_run:
            logger.info("DRY RUN: Skipping database update.")
            logger.info(f"Sample update: {updates[0]}")
            return

        # 3. Perform Updates
        logger.info("Updating database...")
        cursor.executemany(
            "UPDATE market_data SET fear_greed_index = ? WHERE timestamp = ? AND symbol = ?",
            updates
        )
        conn.commit()
        logger.info(f"Successfully updated {cursor.rowcount} rows.")

    except sqlite3.Error as e:
        logger.error(f"Database error: {e}", exc_info=True)
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Backfill Fear & Greed Index in DB")
    parser.add_argument("--db", default="data/tiburon_lair.db", help="Path to database file")
    parser.add_argument("--dry-run", action="store_true", help="Run without modifying DB")
    args = parser.parse_args()

    backfill_fng(db_path=args.db, dry_run=args.dry_run)
