import sqlite3
import os

db_path = 'data/tiburon_lair.db'

if not os.path.exists(db_path):
    print(f"ERROR: Database file not found at {db_path}")
else:
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("--- Tables ---")
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print(tables)
        
        if ('trade_log',) in tables:
            print("\n--- trade_log Columns ---")
            cursor.execute("PRAGMA table_info(trade_log);")
            columns = cursor.fetchall()
            for col in columns:
                print(col)
        else:
            print("\nERROR: trade_log table MISSING!")
            
        conn.close()
    except Exception as e:
        print(f"Database error: {e}")
