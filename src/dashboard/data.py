import sqlite3
import pandas as pd
import logging
from src.database.manager import DB_FILE

logger = logging.getLogger(__name__)

def get_connection():
    return sqlite3.connect(DB_FILE)

def get_trades_df():
    """
    Fetches the trade log from the database.
    """
    try:
        with get_connection() as conn:
            df = pd.read_sql_query("SELECT * FROM trade_log ORDER BY timestamp DESC", conn)
            if not df.empty and 'timestamp' in df.columns:
                 # Try parsing ISO format first
                 df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
            return df
    except Exception as e:
        logger.error(f"Error fetching trades: {e}")
        return pd.DataFrame()

def get_market_data_df(symbol: str, limit: int = 1000):
    """
    Fetches market data for a specific symbol.
    """
    try:
        with get_connection() as conn:
            query = """
                SELECT * FROM market_data
                WHERE symbol = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """
            df = pd.read_sql_query(query, conn, params=(symbol, limit))
            if not df.empty and 'timestamp' in df.columns:
                # timestamp in market_data is INTEGER (Unix timestamp)
                df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')
                df.set_index('datetime', inplace=True)
                df.sort_index(inplace=True)
            return df
    except Exception as e:
        logger.error(f"Error fetching market data for {symbol}: {e}")
        return pd.DataFrame()

def get_performance_metrics():
    """
    Calculates basic performance metrics from the trade log.
    """
    df = get_trades_df()
    if df.empty:
        return {
            'total_trades': 0,
            'win_rate': 0.0,
            'long_count': 0,
            'short_count': 0,
            'pending_count': 0
        }

    total_trades = len(df)
    closed_trades = df[df['outcome'].isin(['WIN', 'LOSS'])]
    wins = len(closed_trades[closed_trades['outcome'] == 'WIN'])
    win_rate = (wins / len(closed_trades) * 100) if not closed_trades.empty else 0.0

    return {
        'total_trades': total_trades,
        'win_rate': round(win_rate, 2),
        'long_count': len(df[df['decision'] == 'LONG']),
        'short_count': len(df[df['decision'] == 'SHORT']),
        'pending_count': len(df[df['outcome'] == 'PENDING'])
    }
