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
            fear_greed_index REAL,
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
            stop_loss REAL,
            take_profit REAL,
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
            whale_alert REAL,
            session_id TEXT,
            exit_price REAL,
            pnl_percent REAL
        )
    """)
    
    # Simple migration: Check if columns exist, if not add them.
    # We do this inside _create_tables or separate? _create_tables is called by initialize_db.
    # Let's add it here to ensure it runs.
    try:
        cursor.execute("SELECT stop_loss FROM trade_log LIMIT 1")
    except sqlite3.OperationalError:
        logger.info("Migrating DB: Adding 'stop_loss' column to trade_log table.")
        cursor.execute("ALTER TABLE trade_log ADD COLUMN stop_loss REAL")

    try:
        cursor.execute("SELECT take_profit FROM trade_log LIMIT 1")
    except sqlite3.OperationalError:
        logger.info("Migrating DB: Adding 'take_profit' column to trade_log table.")
        cursor.execute("ALTER TABLE trade_log ADD COLUMN take_profit REAL")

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
            whale_alert_signal REAL,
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

    # Strategy Parameter Optimization History
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS strategy_parameter_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp INTEGER NOT NULL,
            regime TEXT NOT NULL,
            parameters_json TEXT NOT NULL,
            score REAL
        )
    """)

    # System Health Metrics
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS system_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp INTEGER,
            cpu_percent REAL,
            memory_mb REAL,
            context TEXT,
            execution_time REAL
        )
    """)

    # Neural Memory (User Intent Persistence)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS neural_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp INTEGER NOT NULL,
            content TEXT NOT NULL,
            source TEXT DEFAULT 'NEURAL_LINK',
            is_pinned INTEGER DEFAULT 0
        )
    """)

    # --- MIGRACIÓN DE COLUMNAS (Para DBs existentes) ---
    for table, columns in {
        "trade_log": ["echo", "ecosystem", "vision", "llm", "whale_alert", "symbol", "session_id", "exit_price", "pnl_percent"],
        "trade_signatures": ["echo_signal", "ecosystem_signal", "vision_signal", "llm_signal", "whale_alert_signal"],
        "market_data": ["whale_tx_100k", "whale_tx_1m", "fear_greed_index"],
        "neural_memory": ["is_pinned"]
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

    # --- INDICES (Performance Optimization) ---
    # Indices must be created AFTER columns are potentially added by migration logic.
    indices = [
        "CREATE INDEX IF NOT EXISTS idx_trade_log_timestamp ON trade_log (timestamp)",
        "CREATE INDEX IF NOT EXISTS idx_trade_log_session_id ON trade_log (session_id)",
        "CREATE INDEX IF NOT EXISTS idx_trade_log_outcome ON trade_log (outcome)",
        "CREATE INDEX IF NOT EXISTS idx_trade_log_regime ON trade_log (market_regime)",
        "CREATE INDEX IF NOT EXISTS idx_trade_signatures_trade_id ON trade_signatures (trade_id)",
        "CREATE INDEX IF NOT EXISTS idx_llm_logs_session_id ON llm_analysis_logs (session_id)",
        "CREATE INDEX IF NOT EXISTS idx_market_data_symbol_timestamp ON market_data (symbol, timestamp)",
    ]
    for idx_sql in indices:
        cursor.execute(idx_sql)

    conn.commit()
    logger.debug(f"{__name__}._create_tables completed.")

def initialize_database(db_path: str = DB_FILE, connection: sqlite3.Connection = None):
    """
    Initializes the database and creates tables if they don't exist.
    Can use a provided connection or create a new one.
    """
    logger.debug(f"Executing {__name__}.initialize_database...")
    
    # Ensure the data directory exists
    if db_path != ":memory:":
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

    if connection:
        _create_tables(connection)
    else:
        conn = sqlite3.connect(db_path)
        try:
            # We explicitly call create tables to ensure schema exists
            _create_tables(conn)
        finally:
            conn.close()
            
    logger.debug(f"{__name__}.initialize_database completed.")

def save_timeseries_data(symbol: str, data: dict, vader_score: float, fear_greed_history: list = None, db_file: str = DB_FILE):
    """
    Processes and saves the complete timeseries data into the database.

    Args:
        symbol: The asset symbol (e.g., BTCUSDT).
        data: Dictionary containing timeseries data (OHLCV, etc.).
        vader_score: The current fused sentiment score.
        fear_greed_history: Optional list of dictionaries [{'timestamp': int, 'value': int}] for Fear & Greed Index.
        db_file: Path to the database file.
    """
    logger.debug(f"Executing {__name__}.save_timeseries_data for symbol {symbol}...")
    if not data or not data.get('ohlcv'):
        logger.warning("DB Manager: No data or OHLCV data to save.")
        logger.debug(f"{__name__}.save_timeseries_data completed early: no data.")
        return

    # Convert all timeseries data to pandas DataFrames
    dfs = {}
    for key, value in data.items():
        if isinstance(value, list) and value and isinstance(value[0], dict):
            df = pd.DataFrame(value)
            if 'datetime' in df.columns:
                df['datetime'] = pd.to_datetime(df['datetime'])
            elif 'timestamp' in df.columns:
                df['datetime'] = pd.to_datetime(df['timestamp'])
                df.drop(columns=['timestamp'], inplace=True)
            else:
                logger.warning(f"DB Manager: Metric '{key}' has no time column. Skipping.")
                continue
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

    # Process Fear & Greed History if provided
    if fear_greed_history:
        try:
            fng_df = pd.DataFrame(fear_greed_history)
            if not fng_df.empty and 'timestamp' in fng_df.columns and 'value' in fng_df.columns:
                # Convert F&G timestamp (unix int) to datetime
                fng_df['datetime'] = pd.to_datetime(fng_df['timestamp'], unit='s')

                # We normalize both to date to join, assuming daily F&G
                fng_df['date'] = fng_df['datetime'].dt.date
                merged_df['date'] = merged_df.index.date

                # Prepare F&G for merge: keep date and value, rename value
                fng_to_merge = fng_df[['date', 'value']].rename(columns={'value': 'fear_greed_index'})
                # Drop duplicates just in case
                fng_to_merge = fng_to_merge.drop_duplicates(subset=['date'])

                # Merge
                merged_df = merged_df.reset_index().merge(fng_to_merge, on='date', how='left').set_index('datetime')

                # Cleanup
                if 'date' in merged_df.columns:
                    merged_df.drop(columns=['date'], inplace=True)
            else:
                 merged_df['fear_greed_index'] = None
        except Exception as e:
            logger.error(f"Error merging Fear & Greed history: {e}")
            merged_df['fear_greed_index'] = None
    else:
        merged_df['fear_greed_index'] = None

    # Prepare data for insertion
    merged_df['timestamp'] = (merged_df.index.astype(int) / 10**9).astype(int)

    db_columns = [
        'timestamp', 'symbol', 'open', 'high', 'low', 'close', 'volume',
        'sentiment_santiment', 'sentiment_vader', 'onchain_netflow',
        'derivatives_open_interest', 'funding_rate', 'social_volume',
        'exchange_inflow', 'exchange_outflow',
        'whale_tx_100k', 'whale_tx_1m',
        'fear_greed_index'
    ]

    for col in db_columns:
        if col not in merged_df.columns:
            merged_df[col] = None

    final_df = merged_df[db_columns]

    conn = sqlite3.connect(db_file)
    try:
        cursor = conn.cursor()
        for _, row in final_df.iterrows():
            cursor.execute("""
                INSERT OR IGNORE INTO market_data VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, tuple(row))
        conn.commit()
    finally:
        conn.close()
    logger.info(f"DB Manager: Saved {len(final_df)} rows of timeseries data for {symbol}.")
    logger.debug(f"{__name__}.save_timeseries_data completed.")


def update_latest_price(timestamp: int, symbol: str, price: float, db_file: str = DB_FILE):
    """
    Inserts a new price record for the light cycle.
    This function will create a new row with the live price, leaving other metrics null.
    """
    logger.debug(f"Executing {__name__}.update_latest_price...")
    conn = sqlite3.connect(db_file)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO market_data (timestamp, symbol, open, high, low, close)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (timestamp, symbol, price, price, price, price))
        conn.commit()
        logger.debug(f"DB Manager: Inserted new light-cycle price for {symbol} at {price}.")
    finally:
        conn.close()
    logger.debug(f"{__name__}.update_latest_price completed.")


def get_historical_fused_sentiment(db_file: str = DB_FILE) -> pd.Series:
    """
    Retrieves historical sentiment data, calculates the fused score,
    and returns it as a pandas Series.
    """
    logger.debug(f"Executing {__name__}.get_historical_fused_sentiment...")
    conn = sqlite3.connect(db_file)
    try:
        # Query for the raw sentiment scores
        query = "SELECT sentiment_santiment, sentiment_vader FROM market_data"
        df = pd.read_sql_query(query, conn)
    finally:
        conn.close()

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

    conn = sqlite3.connect(db_file)
    try:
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
    finally:
        conn.close()
    logger.debug(f"Saved {len(trace_data)} LLM log entries for session {session_id}.")


def save_strategy_parameters(regime: str, params: dict, score: float, db_file: str = DB_FILE):
    """
    Saves the optimized strategy parameters to the history table.
    """
    logger.debug(f"Executing {__name__}.save_strategy_parameters for regime {regime}...")

    timestamp = int(time.time())
    params_json = json.dumps(params, ensure_ascii=False)

    conn = sqlite3.connect(db_file)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO strategy_parameter_history (timestamp, regime, parameters_json, score)
            VALUES (?, ?, ?, ?)
        """, (timestamp, regime, params_json, score))
        conn.commit()
    finally:
        conn.close()
    logger.debug(f"Saved optimized parameters for {regime} (Score: {score}).")


def save_system_metrics(cpu_percent: float, memory_mb: float, context: str, execution_time: float = None, db_file: str = DB_FILE):
    """
    Saves system performance metrics to the database.
    """
    timestamp = int(time.time())
    conn = sqlite3.connect(db_file)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO system_metrics (timestamp, cpu_percent, memory_mb, context, execution_time)
            VALUES (?, ?, ?, ?, ?)
        """, (timestamp, cpu_percent, memory_mb, context, execution_time))
        conn.commit()
    except Exception as e:
        logger.error(f"Error saving system metrics: {e}")
    finally:
        conn.close()


def save_neural_memory(content: str, source: str = "NEURAL_LINK", is_pinned: bool = False, db_file: str = DB_FILE):
    """
    Saves a new thought or instruction to the Neural Memory stream.
    """
    logger.debug(f"Executing {__name__}.save_neural_memory...")
    timestamp = int(time.time())
    pinned_val = 1 if is_pinned else 0
    conn = sqlite3.connect(db_file)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO neural_memory (timestamp, content, source, is_pinned)
            VALUES (?, ?, ?, ?)
        """, (timestamp, content, source, pinned_val))
        conn.commit()
        logger.info(f"🧠 Neural Memory Saved (Pinned={is_pinned}): New thought persisted.")
    except Exception as e:
        logger.error(f"Error saving neural memory: {e}")
    finally:
        conn.close()


def get_recent_neural_memories(limit: int = 5, db_file: str = DB_FILE) -> list:
    """
    Retrieves the most recent memories from the stream, ensuring pinned memories are always included.
    Strategy:
    1. Fetch all pinned memories.
    2. Fetch top N unpinned memories (recent).
    3. Merge and sort by timestamp.
    """
    conn = sqlite3.connect(db_file)
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Fetch Pinned
        cursor.execute("""
            SELECT timestamp, content, source, is_pinned
            FROM neural_memory
            WHERE is_pinned = 1
            ORDER BY timestamp ASC
        """)
        pinned_rows = [dict(row) for row in cursor.fetchall()]

        # Fetch Recent Unpinned (Handle NULLs from migration)
        cursor.execute("""
            SELECT timestamp, content, source, is_pinned
            FROM neural_memory
            WHERE (is_pinned = 0 OR is_pinned IS NULL)
            ORDER BY timestamp DESC
            LIMIT ?
        """, (limit,))
        recent_rows = [dict(row) for row in cursor.fetchall()]

        # Combine
        all_memories = pinned_rows + recent_rows

        # Sort chronologically (Oldest first for context flow)
        all_memories.sort(key=lambda x: x['timestamp'])

        return all_memories
    except Exception as e:
        logger.error(f"Error retrieving neural memories: {e}")
        return []
    finally:
        conn.close()


def get_latest_neural_memory(db_file: str = DB_FILE) -> dict:
    """
    Retrieves the absolute latest memory to check for duplicates.
    """
    try:
        memories = get_recent_neural_memories(limit=1, db_file=db_file)
        return memories[0] if memories else None
    except Exception as e:
        logger.error(f"Error retrieving latest neural memory: {e}")
        return None
