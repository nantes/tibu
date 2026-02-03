import sqlite3

DB_FILE = "data/tiburon_lair.db"

try:
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Check tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print(f"Tables found: {tables}")
    
    # Check market_data
    print("\n--- Market Data Summary ---")
    cursor.execute("SELECT Count(*) FROM market_data")
    print(f"Total Rows: {cursor.fetchone()[0]}")
    
    cursor.execute("SELECT DISTINCT symbol FROM market_data")
    print(f"Symbols found: {cursor.fetchall()}")

    print("\n--- Recent Data (timestamp, symbol, close) ---")
    cursor.execute("SELECT timestamp, symbol, close FROM market_data ORDER BY timestamp DESC LIMIT 5")
    for row in cursor.fetchall():
        print(row)

    print("\n--- Trade Log Summary (PENDING) ---")
    cursor.execute("SELECT * FROM trade_log WHERE outcome = 'PENDING'")
    pending_trades = cursor.fetchall()
    if pending_trades:
        print(f"Found {len(pending_trades)} PENDING trades:")
        # Get column names
        names = [description[0] for description in cursor.description]
        print(f"Columns: {names}")
        for row in pending_trades:
            print(row)
    else:
        print("No PENDING trades found.")

    print("\n--- Recent Closed Trades ---")
    cursor.execute("SELECT * FROM trade_log WHERE outcome != 'PENDING' ORDER BY timestamp DESC LIMIT 5")
    closed_trades = cursor.fetchall()
    for row in closed_trades:
        print(row)
        
except Exception as e:
    print(f"Error: {e}")
finally:
    if 'conn' in locals():
        conn.close()
