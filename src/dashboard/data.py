import sqlite3
import pandas as pd
import logging
import json
from datetime import datetime, timedelta, timezone
from src.database.manager import DB_FILE

logger = logging.getLogger(__name__)

def get_connection():
    return sqlite3.connect(DB_FILE)

def get_trades_df():
    """
    Fetches the trade log from the database.
    """
    conn = get_connection()
    try:
        df = pd.read_sql_query("SELECT * FROM trade_log ORDER BY timestamp DESC", conn)
        if not df.empty and 'timestamp' in df.columns:
             # Try parsing ISO format first
             df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        return df
    except Exception as e:
        logger.error(f"Error fetching trades: {e}")
        return pd.DataFrame()
    finally:
        conn.close()

def get_market_data_df(symbol: str, limit: int = 1000):
    """
    Fetches market data for a specific symbol.
    """
    conn = get_connection()
    try:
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
    finally:
        conn.close()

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

def get_llm_performance_metrics(lookback_days: int = 30) -> pd.DataFrame:
    """
    Analyzes the database to calculate performance metrics for each (Role, Provider, Model) tuple.
    Returns a DataFrame with columns: [role, provider, model, total_trades, win_rate, max_drawdown, score]
    """
    try:
        cutoff_date = (datetime.now(timezone.utc) - timedelta(days=lookback_days)).isoformat()

        query = """
        SELECT
            l.role,
            l.provider,
            l.model,
            t.outcome,
            t.entry_price,
            t.pnl_percent,
            t.timestamp
        FROM trade_log t
        JOIN llm_analysis_logs l ON t.session_id = l.session_id
        WHERE t.timestamp >= ?
          AND t.outcome IN ('WIN', 'LOSS')
        """

        conn = get_connection()
        try:
            df = pd.read_sql_query(query, conn, params=(cutoff_date,))
        finally:
            conn.close()

        if df.empty:
            return pd.DataFrame()

        # Group by Role, Provider, Model
        results = []
        grouped = df.groupby(['role', 'provider', 'model'])

        for (role, provider, model), group in grouped:
            total_trades = len(group)
            wins = len(group[group['outcome'] == 'WIN'])
            losses = len(group[group['outcome'] == 'LOSS'])
            win_rate = (wins / total_trades) if total_trades > 0 else 0.0

            # --- Drawdown Calculation ---
            # Sort by timestamp to ensure correct sequence
            group_sorted = group.sort_values(by='timestamp')

            equity = 1.0
            peak = 1.0
            max_drawdown = 0.0

            for _, row in group_sorted.iterrows():
                pnl = row['pnl_percent']

                # Fallback for legacy data or missing PnL
                if pd.isna(pnl):
                    if row['outcome'] == 'WIN':
                        pnl = 0.02 # Assume 2% win
                    else:
                        pnl = -0.01 # Assume 1% loss

                equity *= (1 + pnl)

                if equity > peak:
                    peak = equity

                drawdown = (equity - peak) / peak
                if drawdown < max_drawdown:
                    max_drawdown = drawdown

            # Score: Win Rate weighted by volume (robustness) and penalized by Drawdown (risk)
            # (1 + max_drawdown) is a factor <= 1 (since max_drawdown is negative)
            risk_factor = max(0.0, 1.0 + max_drawdown)  # Ensure non-negative
            volume_factor = (1 - 1 / (total_trades + 1))

            score = win_rate * volume_factor * risk_factor

            results.append({
                "role": role,
                "provider": provider,
                "model": model,
                "total_trades": total_trades,
                "wins": wins,
                "losses": losses,
                "win_rate": round(win_rate * 100, 2), # Display as %
                "max_drawdown": round(max_drawdown * 100, 2), # Display as %
                "score": round(score, 4)
            })

        results_df = pd.DataFrame(results)
        return results_df.sort_values(by=["role", "score"], ascending=[True, False])

    except Exception as e:
        logger.error(f"Error evaluating LLM performance: {e}")
        return pd.DataFrame()


def get_strategy_parameter_history(regime: str = None) -> pd.DataFrame:
    """
    Fetches the history of optimized strategy parameters.
    Returns a DataFrame with columns: [id, timestamp, regime, score, datetime, param1, param2, ...]
    """
    try:
        query = "SELECT * FROM strategy_parameter_history"
        params = []
        if regime:
            query += " WHERE regime = ?"
            params.append(regime)
        query += " ORDER BY timestamp ASC"

        conn = get_connection()
        try:
            df = pd.read_sql_query(query, conn, params=tuple(params))
        finally:
            conn.close()

        if df.empty:
            return pd.DataFrame()

        # Parse JSON parameters
        expanded_rows = []
        for _, row in df.iterrows():
            row_dict = row.to_dict()
            try:
                params_dict = json.loads(row['parameters_json'])
                row_dict.update(params_dict)
            except Exception:
                pass
            expanded_rows.append(row_dict)

        df_final = pd.DataFrame(expanded_rows)

        # Convert timestamp to datetime
        if 'timestamp' in df_final.columns:
            df_final['datetime'] = pd.to_datetime(df_final['timestamp'], unit='s')

        return df_final

    except Exception as e:
        # If the table doesn't exist yet (before first run/migration), this might fail gracefully
        if "no such table" in str(e):
            return pd.DataFrame()
        logger.error(f"Error fetching parameter history: {e}")
        return pd.DataFrame()


def get_cumulative_pnl_history(start_date: datetime = None) -> pd.DataFrame:
    """
    Fetches trade history and calculates cumulative PnL over time.
    Returns DataFrame with [datetime, pnl_percent, cumulative_pnl, equity].
    """
    try:
        query = "SELECT timestamp, pnl_percent, outcome FROM trade_log WHERE outcome IN ('WIN', 'LOSS') ORDER BY timestamp ASC"
        conn = get_connection()
        try:
            df = pd.read_sql_query(query, conn)
        finally:
            conn.close()

        if df.empty:
            return pd.DataFrame()

        # Parse timestamp (TEXT ISO format)
        df['datetime'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df = df.dropna(subset=['datetime']).sort_values('datetime')

        if start_date:
            df = df[df['datetime'] >= start_date]

        # Handle missing pnl_percent
        # If pnl_percent is None, estimate from outcome
        def fill_pnl(row):
            if pd.notna(row['pnl_percent']):
                return row['pnl_percent']
            if row['outcome'] == 'WIN':
                return 0.02
            if row['outcome'] == 'LOSS':
                return -0.01
            return 0.0

        df['realized_pnl'] = df.apply(fill_pnl, axis=1)

        # Calculate Cumulative PnL (sum) and Equity (compound)
        df['cumulative_pnl'] = df['realized_pnl'].cumsum()

        # Equity curve starting at 1.0
        df['equity'] = (1 + df['realized_pnl']).cumprod()

        return df[['datetime', 'realized_pnl', 'cumulative_pnl', 'equity']]

    except Exception as e:
        logger.error(f"Error calculating PnL history: {e}")
        return pd.DataFrame()


def get_system_metrics(limit: int = 500) -> pd.DataFrame:
    """
    Fetches system performance metrics.
    Returns DataFrame with [id, timestamp, datetime, cpu_percent, memory_mb, context, execution_time].
    """
    try:
        query = "SELECT * FROM system_metrics ORDER BY timestamp DESC LIMIT ?"
        conn = get_connection()
        try:
            df = pd.read_sql_query(query, conn, params=(limit,))
        finally:
            conn.close()

        if not df.empty:
            df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')
            # Sort by datetime asc for plotting
            df = df.sort_values('datetime')
        return df

    except Exception as e:
        # Table might not exist yet
        if "no such table" in str(e):
             return pd.DataFrame()
        logger.error(f"Error fetching system metrics: {e}")
        return pd.DataFrame()
