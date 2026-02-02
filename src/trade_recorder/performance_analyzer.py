import pandas as pd
import sqlite3
import logging
import datetime
from src.database.manager import DB_FILE

logger = logging.getLogger(__name__)

def update_kpi_file(metrics: dict, filepath: str = "KPI.md"):
    """
    Updates the KPI.md file with the latest performance metrics.
    """
    try:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Safe extraction of metrics with defaults
        total_trades = metrics.get('total_trades', 0)
        win_rate = metrics.get('win_rate', 0.0)
        profit_factor = metrics.get('profit_factor', 0.0) # Assuming this might be added later or calculated

        content = f"""# TIBURÓN-01: Key Performance Indicators (KPIs)

Este documento rastrea las métricas críticas de rendimiento del depredador. Los datos se extraen de `data/tiburon_lair.db`.
**Última Actualización:** {timestamp}

## 1. Rendimiento Global

| Métrica | Valor | Descripción |
| :--- | :--- | :--- |
| **Total Trades** | {total_trades} | Número total de decisiones de trading ejecutadas. |
| **Win Rate** | {win_rate}% | Porcentaje de operaciones cerradas con éxito (WIN). |
| **Profit Factor** | {profit_factor} | Relación entre ganancias brutas y pérdidas brutas. |

## 2. Eficacia Sensorial (Win Rate por Capa)

Rastreo de qué "sentidos" están proporcionando las señales más precisas.

"""
        win_rates = metrics.get('win_rate_by_layer', {})

        if win_rates:
            # Sort by win rate descending
            sorted_layers = sorted(win_rates.items(), key=lambda item: item[1]['win_rate'], reverse=True)

            content += "| Capa Sensorial | Win Rate | Trades Participados |\n"
            content += "| :--- | :--- | :--- |\n"

            for layer, data in sorted_layers:
                content += f"| **{layer.capitalize()}** | {data['win_rate']}% | {data['trades']} |\n"
        else:
            content += "*No hay datos suficientes para desglosar por capa.*\n"

        content += f"""
## 3. Estado de la Guarida (Database)

*   **Registros de Mercado:** (Ver logs de sistema)
*   **Firmas de Echo:** (Ver logs de sistema)

---
*Nota: Este archivo se actualiza automáticamente al final de cada ciclo de caza.*
"""

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"KPI file updated at {filepath}")

    except Exception as e:
        logger.error(f"Failed to update KPI file: {e}")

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
    signal_columns = [
        'technical', 'sentiment', 'derivatives', 'onchain', 'volatility',
        'microstructure', 'fear_greed', 'echo', 'ecosystem',
        'vision', 'llm', 'whale_alert'
    ]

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
