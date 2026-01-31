import sqlite3
import pandas as pd
import json
import time
from datetime import datetime, timedelta
import random
import os

DB_FILE = "data/tiburon_lair.db"

def setup_dummy_data():
    # Ensure dir exists
    os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)

    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Create tables if they don't exist (copy schema from manager.py briefly or rely on manager if imported)
    # We'll just execute create if not exists for the ones we need
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS strategy_parameter_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp INTEGER NOT NULL,
            regime TEXT NOT NULL,
            parameters_json TEXT NOT NULL,
            score REAL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trade_log (
            trade_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            symbol TEXT,
            decision TEXT NOT NULL,
            outcome TEXT,
            entry_price REAL,
            quantity REAL,
            market_regime TEXT,
            technical REAL,
            sentiment REAL,
            derivatives REAL,
            onchain REAL,
            volatility REAL,
            microstructure REAL,
            fear_greed REAL,
            echo REAL,
            ecosystem REAL,
            vision REAL,
            llm REAL,
            session_id TEXT,
            exit_price REAL,
            pnl_percent REAL
        )
    """)

    # Clean existing dummy data
    cursor.execute("DELETE FROM strategy_parameter_history")
    cursor.execute("DELETE FROM trade_log")

    # Generate Strategy Parameters History
    start_time = datetime.now() - timedelta(days=30)

    print("Inserting Strategy Parameters...")
    # Generate specific events for Uptrend so we can select it in dashboard
    regime = 'Uptrend'
    for i in range(5):
        timestamp = int((start_time + timedelta(days=i*5)).timestamp())
        score = 0.6 + (i * 0.05)
        params = {
            "rsi_len": 14 + (i*2),
            "sma_len": 50,
            "_stability_score": score
        }
        cursor.execute("""
            INSERT INTO strategy_parameter_history (timestamp, regime, parameters_json, score)
            VALUES (?, ?, ?, ?)
        """, (timestamp, regime, json.dumps(params), score))

    # Generate Trade Log (PnL)
    print("Inserting Trade Log...")
    current_time = start_time
    for i in range(100):
        current_time += timedelta(hours=6)
        outcome = random.choice(['WIN', 'WIN', 'LOSS']) # Bias to win for nice graph
        pnl = 0.02 if outcome == 'WIN' else -0.01

        cursor.execute("""
            INSERT INTO trade_log (timestamp, decision, outcome, pnl_percent, market_regime)
            VALUES (?, ?, ?, ?, ?)
        """, (current_time.isoformat(), 'LONG', outcome, pnl, regime))

    conn.commit()
    conn.close()
    print("Dummy data setup complete.")

if __name__ == "__main__":
    setup_dummy_data()
