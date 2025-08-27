import pandas as pd
import sqlite3
import logging
from src.database.manager import DB_FILE

logger = logging.getLogger(__name__)

def analyze_performance(db_file: str = DB_FILE) -> dict:
    """
    Analyzes the performance from the trade_log table in the database.

    :param db_file: Optional path to a database file for testing.
    :return: A dictionary containing performance metrics.
    """
    logger.debug(f"Executing {__name__}.analyze_performance...")
    try:
        with sqlite3.connect(db_file) as conn:
            # Query the trade_log table
            df = pd.read_sql_query("SELECT * FROM trade_log", conn)
    except (pd.errors.DatabaseError, sqlite3.OperationalError) as e:
        # This can happen if the DB exists but the table doesn't, or other SQL errors.
        logger.warning(f"Database operational error (e.g., table not found): {e}")
        logger.debug(f"{__name__}.analyze_performance completed early: DB error.")
        return {'total_trades': 0, 'win_rate': 0, 'win_rate_by_layer': {}}
    except (sqlite3.Error, FileNotFoundError) as e:
        logger.error(f"Fallo en {__name__} al leer el log de trades desde la base de datos: {e}")
        logger.debug(f"{__name__}.analyze_performance completed early: DB error.")
        return {'total_trades': 0, 'win_rate': 0, 'win_rate_by_layer': {}}

    if df.empty:
        logger.info("Trade log is empty. No performance to analyze.")
        logger.debug(f"{__name__}.analyze_performance completed. Result: No trades.")
        return {'total_trades': 0, 'win_rate': 0, 'win_rate_by_layer': {}}

    # Filter out pending trades for win rate calculation
    closed_trades_df = df[df['outcome'].isin(['WIN', 'LOSS'])].copy()

    if closed_trades_df.empty:
        logger.info("No closed trades found. No performance to analyze.")
        logger.debug(f"{__name__}.analyze_performance completed. Result: No closed trades.")
        return {'total_trades': 0, 'win_rate': 0, 'win_rate_by_layer': {}}

    total_trades = len(closed_trades_df)
    wins = len(closed_trades_df[closed_trades_df['outcome'] == 'WIN'])
    win_rate = (wins / total_trades) * 100 if total_trades > 0 else 0
    logger.info(f"Overall performance: {win_rate:.2f}% win rate over {total_trades} trades.")

    win_rate_by_layer = {}
    # Use the correct signal column names from the database table
    signal_columns = ['technical', 'sentiment', 'derivatives', 'onchain', 'volatility']

    for col_name in signal_columns:
        if col_name not in closed_trades_df.columns:
            continue

        # Ensure the column is numeric and filter for non-NEUTRAL (0) signals
        closed_trades_df[col_name] = pd.to_numeric(closed_trades_df[col_name], errors='coerce').fillna(0)
        active_trades = closed_trades_df[closed_trades_df[col_name] != 0]

        if not active_trades.empty:
            layer_wins = len(active_trades[active_trades['outcome'] == 'WIN'])
            layer_total = len(active_trades)
            layer_win_rate = (layer_wins / layer_total) * 100 if layer_total > 0 else 0
            win_rate_by_layer[col_name] = {'win_rate': round(layer_win_rate, 2), 'trades': layer_total}
        else:
            win_rate_by_layer[col_name] = {'win_rate': 0, 'trades': 0}

    logger.info(f"Win rates by layer: {win_rate_by_layer}")

    result = {
        'total_trades': total_trades,
        'win_rate': round(win_rate, 2),
        'win_rate_by_layer': win_rate_by_layer
    }
    logger.debug(f"{__name__}.analyze_performance completed. Result: {result}")
    return result
