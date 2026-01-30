# This file will contain the database management logic.
import sqlite3
import pandas as pd
from datetime import datetime
import os
import logging
import json
import time

from src.config.manager import ConfigManager

logger = logging.getLogger(__name__)

DB_FILE = "data/tiburon_lair.db"


def _create_tables(conn):
    """Internal function to create tables using a provided connection."""
    logger.debug(f"Executing {__name__}._create_tables...")
    cursor = conn.cursor()
    # The CREATE TABLE statements are idempotent, so they're safe to run every time.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS market_data (
            timestamp INTEGER PRIMARY KEY,
            symbol TEXT,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume REAL,
            sentiment_santiment REAL,
            sentiment_vader REAL,
            onchain_netflow REAL,
            derivatives_open_interest REAL,
            funding_rate REAL,
            social_volume REAL,
            exchange_inflow REAL,
            exchange_outflow REAL,
            whale_tx_100k REAL,
            whale_tx_1m REAL,
            UNIQUE(timestamp, symbol)
        )
    """)

    # Trade Log Table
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

    # Trade Signatures Table for the Echo Sense
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trade_signatures (
            signature_id INTEGER PRIMARY KEY AUTOINCREMENT,
            trade_id INTEGER,
            outcome TEXT NOT NULL,
            technical_signal REAL,
            sentiment_signal REAL,
            derivatives_signal REAL,
            onchain_signal REAL,
            volatility_value REAL,
            microstructure_signal REAL,
            fear_greed_signal REAL,
            echo_signal REAL,
            ecosystem_signal REAL,
            vision_signal REAL,
            llm_signal REAL,
            FOREIGN KEY (trade_id) REFERENCES trade_log (trade_id)
        )
    """)

    # LLM Agent Performance Logs
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS llm_analysis_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            timestamp INTEGER,
            symbol TEXT,
            role TEXT,
            provider TEXT,
            model TEXT,
            output_json TEXT,
            execution_time_ms INTEGER
        )
    """)

    # --- MIGRACIÓN DE COLUMNAS (Para DBs existentes) ---
    for table, columns in {
        "trade_log": ["echo", "ecosystem", "vision", "llm", "symbol", "session_id", "exit_price", "pnl_percent"],
        "trade_signatures": ["echo_signal", "ecosystem_signal", "vision_signal", "llm_signal"],
        "market_data": ["whale_tx_100k", "whale_tx_1m"]
    }.items():
        for col in columns:
            try:
                # Note: Default type is REAL, but session_id is TEXT. SQLite is flexible but cleaner to be explicit if possible.
                # Since this is a simple list iteration, we rely on SQLite dynamic typing or add logic.
                # For simplicity in this generic loop, we assume standard behavior.
                # However, for session_id which is TEXT, adding it here as REAL might be confusing but SQLite doesn't enforce strict types on columns (except INTEGER PRIMARY KEY).
                # To be safer, we can split it or just let it be. SQLite 'REAL' affinity doesn't prevent storing Text.
                # But better to handle session_id specifically if we want TEXT affinity.

                type_decl = "TEXT" if col == "session_id" or col == "symbol" else "REAL"

                cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col} {type_decl}")
                logger.info(f"MIGRACIÓN: Columna '{col}' ({type_decl}) añadida a la tabla '{table}'.")
            except sqlite3.OperationalError:
                # La columna ya existe, lo cual es normal después de la primera vez.
                pass

    conn.commit()
    logger.debug(f"{__name__}._create_tables completed.")

def initialize_database(db_path: str = DB_FILE, connection: sqlite3.Connection = None):
    """
    Initializes the database and creates tables if they don't exist.
    Can use a provided connection or create a new one.
    """
    logger.debug(f"Executing {__name__}.initialize_database...")
    if connection:
        _create_tables(connection)
    else:
        # Ensure the data directory exists, but skip for in-memory databases
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(db_path), exist_ok=True)

        with sqlite3.connect(db_path) as conn:
            _create_tables(conn)
    logger.debug(f"{__name__}.initialize_database completed.")

def save_timeseries_data(symbol: str, data: dict, vader_score: float, db_file: str = DB_FILE):
    """
    Processes and saves the complete timeseries data into the database.
    """
    logger.debug(f"Executing {__name__}.save_timeseries_data for symbol {symbol}...")
    if not data or not data.get('ohlcv'):
        logger.warning("DB Manager: No data or OHLCV data to save.")
        logger.debug(f"{__name__}.save_timeseries_data completed early: no data.")
        return

    # Convert all timeseries data to pandas DataFrames
    dfs = {}
    for key, value in data.items():
        if isinstance(value, list) and value:
            df = pd.DataFrame(value)
            df['datetime'] = pd.to_datetime(df['datetime'])
            df.set_index('datetime', inplace=True)
            # Rename 'value' column to the metric name for clarity after merging
            if 'value' in df.columns:
                df.rename(columns={'value': key}, inplace=True)
            dfs[key] = df

    if 'ohlcv' not in dfs:
        logger.error("DB Manager: OHLCV DataFrame could not be created.")
        logger.debug(f"{__name__}.save_timeseries_data completed with error.")
        return

    # Merge all dataframes on the datetime index
    merged_df = dfs['ohlcv']
    for key, df in dfs.items():
        if key != 'ohlcv':
            merged_df = merged_df.join(df, how='left')

    # Fill NaNs that may result from different time intervals
    merged_df.ffill(inplace=True)

    # Calculate onchain_netflow
    if 'exchange_inflow' in merged_df.columns and 'exchange_outflow' in merged_df.columns:
        merged_df['onchain_netflow'] = merged_df['exchange_inflow'] - merged_df['exchange_outflow']
    else:
        merged_df['onchain_netflow'] = None

    # Add other metrics
    merged_df['symbol'] = symbol
    merged_df['sentiment_vader'] = vader_score
    merged_df['volume'] = None # Not available from the source

    # Rename columns to match DB schema
    merged_df.rename(columns={
        'open_interest': 'derivatives_open_interest',
        'sentiment_balance': 'sentiment_santiment',
        'whale_100k': 'whale_tx_100k',
        'whale_1m': 'whale_tx_1m'
    }, inplace=True)


    # Prepare data for insertion
    merged_df['timestamp'] = (merged_df.index.astype(int) / 10**9).astype(int)

    db_columns = [
        'timestamp', 'symbol', 'open', 'high', 'low', 'close', 'volume',
        'sentiment_santiment', 'sentiment_vader', 'onchain_netflow',
        'derivatives_open_interest', 'funding_rate', 'social_volume',
        'exchange_inflow', 'exchange_outflow',
        'whale_tx_100k', 'whale_tx_1m'
    ]

    for col in db_columns:
        if col not in merged_df.columns:
            merged_df[col] = None

    final_df = merged_df[db_columns]

    with sqlite3.connect(db_file) as conn:
        cursor = conn.cursor()
        for _, row in final_df.iterrows():
            cursor.execute("""
                INSERT OR IGNORE INTO market_data VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, tuple(row))
        conn.commit()
    logger.info(f"DB Manager: Saved {len(final_df)} rows of timeseries data for {symbol}.")
    logger.debug(f"{__name__}.save_timeseries_data completed.")


def update_latest_price(timestamp: int, symbol: str, price: float, db_file: str = DB_FILE):
    """
    Inserts a new price record for the light cycle.
    This function will create a new row with the live price, leaving other metrics null.
    """
    logger.debug(f"Executing {__name__}.update_latest_price...")
    with sqlite3.connect(db_file) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO market_data (timestamp, symbol, open, high, low, close)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (timestamp, symbol, price, price, price, price))
        conn.commit()
        logger.debug(f"DB Manager: Inserted new light-cycle price for {symbol} at {price}.")
    logger.debug(f"{__name__}.update_latest_price completed.")


def get_historical_fused_sentiment(db_file: str = DB_FILE) -> pd.Series:
    """
    Retrieves historical sentiment data, calculates the fused score,
    and returns it as a pandas Series.
    """
    logger.debug(f"Executing {__name__}.get_historical_fused_sentiment...")
    with sqlite3.connect(db_file) as conn:
        # Query for the raw sentiment scores
        query = "SELECT sentiment_santiment, sentiment_vader FROM market_data"
        df = pd.read_sql_query(query, conn)

    # Get fusion weights from config
    config_manager = ConfigManager()
    weights = config_manager.get_sentiment_fusion_weights()
    santiment_weight = weights.get('santiment', 0.5)
    vader_weight = weights.get('vader', 0.5)

    # Calculate the fused score
    fused_score = (df['sentiment_santiment'] * santiment_weight) + \
                  (df['sentiment_vader'] * vader_weight)

    # Drop any rows that couldn't be calculated
    fused_score.dropna(inplace=True)

    logger.debug(f"{__name__}.get_historical_fused_sentiment completed. Returning series of length {len(fused_score)}.")
    return fused_score


def save_llm_analysis_log(session_id: str, symbol: str, trace_data: list, db_file: str = DB_FILE):
    """
    Saves the execution trace of the LLM agents to the database.
    """
    logger.debug(f"Executing {__name__}.save_llm_analysis_log for session {session_id}...")

    if not trace_data:
        logger.warning("No trace data to save.")
        return

    timestamp = int(time.time())

    with sqlite3.connect(db_file) as conn:
        cursor = conn.cursor()
        for step in trace_data:
            role = step.get('role', 'unknown')
            provider = step.get('provider', 'unknown')
            model = step.get('model', 'unknown')
            output = step.get('output', {})
            output_json = json.dumps(output, ensure_ascii=False)
            execution_time = step.get('execution_time_ms', 0)

            cursor.execute("""
                INSERT INTO llm_analysis_logs (session_id, timestamp, symbol, role, provider, model, output_json, execution_time_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (session_id, timestamp, symbol, role, provider, model, output_json, execution_time))

        conn.commit()
    logger.debug(f"Saved {len(trace_data)} LLM log entries for session {session_id}.")
