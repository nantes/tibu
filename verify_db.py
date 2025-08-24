import sqlite3

DB_FILE = "data/tiburon_lair.db"

def verify_db():
    """
    Connects to the database and verifies its contents.
    """
    print("--- Verifying Database ---")
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()

            # 1. Check if table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='market_data'")
            if cursor.fetchone():
                print("Table 'market_data' exists.")
            else:
                print("ERROR: Table 'market_data' does not exist.")
                return

            # 2. Count rows
            cursor.execute("SELECT COUNT(*) FROM market_data")
            row_count = cursor.fetchone()[0]
            print(f"Row count: {row_count}")
            if row_count == 62:
                print("Row count is correct (61 + 1).")
            else:
                print(f"ERROR: Incorrect row count. Expected 62, got {row_count}.")

            # 3. Check last row
            cursor.execute("SELECT * FROM market_data ORDER BY timestamp DESC LIMIT 1")
            last_row = cursor.fetchone()
            print(f"Last row: {last_row}")
            if last_row and last_row[5] == 12345.67: # close price is the 6th column (index 5)
                print("Last row close price is correct.")
            else:
                print("ERROR: Last row close price is incorrect.")

    except sqlite3.Error as e:
        print(f"Database error: {e}")

    print("--- Verification Finished ---")

if __name__ == "__main__":
    verify_db()
