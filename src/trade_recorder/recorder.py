import sqlite3
import logging
from datetime import datetime, timezone
from src.database.manager import DB_FILE

logger = logging.getLogger(__name__)

def record_trade(decision: str, outcome: str, entry_price: float, quantity: float, signals_dict: dict, market_regime: str, symbol: str = None, stop_loss: float = None, take_profit: float = None, session_id: str = None, db_file: str = None) -> int:
    """
    Records a trade decision and its outcome to the database using a dictionary of signals.

    :param db_file: Optional path to a specific database file for recording.
    :param decision: The final trade decision (e.g., 'LONG', 'SHORT').
    :param outcome: The outcome of the trade ('PENDING', 'WIN', 'LOSS').
    :param entry_price: The price at which the trade was entered.
    :param quantity: The quantity of the asset traded.
    :param signals_dict: The dictionary of signals from all layers (e.g., {'technical': 0.8, 'sentiment': -0.5}).
    :param market_regime: The detected market regime at the time of the trade.
    :param symbol: The symbol/slug of the asset traded.
    :param stop_loss: The initial Stop Loss price.
    :param take_profit: The initial Take Profit price.
    :param session_id: The UUID of the analysis session that generated this trade (for LLM correlation).
    :return: The ID of the newly recorded trade.
    """
    logger.debug(f"Executing {__name__}.record_trade...")
    timestamp = datetime.now(timezone.utc).isoformat()

    # Define the full list of expected signal columns in the trade_log table
    signal_columns = ['technical', 'sentiment', 'derivatives', 'onchain', 'volatility', 'microstructure', 'fear_greed', 'echo', 'ecosystem', 'vision', 'llm', 'whale_alert']

    # Prepare column names and their corresponding values for the SQL query
    # This dynamically builds the query based on the signals present in the dictionary
    columns_to_insert = ['timestamp', 'decision', 'outcome', 'entry_price', 'quantity', 'market_regime']
    values_to_insert = [timestamp, decision, outcome, entry_price, quantity, market_regime]

    if symbol:
        columns_to_insert.append('symbol')
        values_to_insert.append(symbol)
        
    if stop_loss is not None:
        columns_to_insert.append('stop_loss')
        values_to_insert.append(stop_loss)
        
    if take_profit is not None:
        columns_to_insert.append('take_profit')
        values_to_insert.append(take_profit)

    if session_id:
        columns_to_insert.append('session_id')
        values_to_insert.append(session_id)

    # Purifica los valores de las señales para asegurar la compatibilidad con la base de datos.
    # Convierte cualquier tipo numérico (ej. numpy.float64) o diccionarios de señales a un float estándar de Python.
    for key in signal_columns:
        if key in signals_dict and signals_dict[key] is not None:
            try:
                if isinstance(signals_dict[key], dict):
                    # Si es un diccionario (como el de sentimiento), preferimos 'signal' o 'fused_score'.
                    val = signals_dict[key].get('signal') if signals_dict[key].get('signal') is not None else signals_dict[key].get('fused_score')
                    signals_dict[key] = float(val) if val is not None else None
                else:
                    signals_dict[key] = float(signals_dict[key])
            except (ValueError, TypeError):
                # Si la conversión falla, registra el problema y establece un valor nulo.
                logging.error(f"No se pudo convertir signals_dict['{key}'] a float. Valor: {signals_dict[key]}. Se usará None.")
                signals_dict[key] = None

    for col in signal_columns:
        columns_to_insert.append(col)
        # Use .get() to safely access the value, providing None if the key is missing
        values_to_insert.append(signals_dict.get(col))

    # Construct the SQL query dynamically
    columns_sql = ", ".join(columns_to_insert)
    placeholders_sql = ", ".join(["?"] * len(columns_to_insert))
    sql = f"INSERT INTO trade_log ({columns_sql}) VALUES ({placeholders_sql})"

    database = db_file or DB_FILE

    conn = sqlite3.connect(database)
    try:
        cursor = conn.cursor()
        cursor.execute(sql, tuple(values_to_insert))
        conn.commit()
        trade_id = cursor.lastrowid
        logger.info(f"Successfully recorded trade {trade_id} to database with {len(signals_dict)} signals.")
        logger.debug(f"{__name__}.record_trade completed. Trade ID: {trade_id}")
        return trade_id
    except sqlite3.Error as e:
        logger.error(f"Fallo en {__name__} al escribir en el log de trades: {e}")
        logger.debug(f"{__name__}.record_trade completed with error.")
        return -1
    finally:
        conn.close()


def update_trade_outcome(trade_id: int, outcome: str, exit_price: float = None, pnl_percent: float = None, db_file: str = None):
    """
    Updates the outcome of a trade and records its signature for learning.

    :param trade_id: The ID of the trade to update.
    :param outcome: The final outcome of the trade ('WIN', 'LOSS').
    :param exit_price: The price at which the trade was closed (optional).
    :param pnl_percent: The realized PnL percentage (optional).
    :param db_file: Optional path to a specific database file.
    """
    logger.debug(f"Executing {__name__}.update_trade_outcome for trade_id {trade_id}...")
    allowed_outcomes = ['WIN', 'LOSS', 'MANUAL_CLOSE', 'LIQUIDATED', 'BREAK_EVEN']
    if outcome not in allowed_outcomes:
        logger.error(f"Invalid outcome '{outcome}' for trade update. Must be one of {allowed_outcomes}.")
        logger.debug(f"{__name__}.update_trade_outcome completed early: invalid outcome.")
        return

    # Expanded list of signals to retrieve from the trade_log
    signal_columns = [
        'technical', 'sentiment', 'derivatives', 'onchain', 'volatility',
        'microstructure', 'fear_greed', 'echo', 'ecosystem', 'vision', 'llm', 'whale_alert'
    ]
    get_signals_sql = f"SELECT {', '.join(signal_columns)} FROM trade_log WHERE trade_id = ?"
    database = db_file or DB_FILE

    conn = sqlite3.connect(database)
    try:
        cursor = conn.cursor()

        # Retrieve the signals associated with the trade
        cursor.execute(get_signals_sql, (trade_id,))
        signals = cursor.fetchone()

        if not signals:
            logger.error(f"No trade found with ID {trade_id} to update.")
            logger.debug(f"{__name__}.update_trade_outcome completed, trade not found.")
            return

        # Begin transaction
        cursor.execute("BEGIN")

        try:
            # 1. Insert the signature into trade_signatures
            # The column names in trade_signatures should correspond to signal_columns
            signature_signal_columns = [
                'technical_signal', 'sentiment_signal', 'derivatives_signal',
                'onchain_signal', 'volatility_value', 'microstructure_signal',
                'fear_greed_signal', 'echo_signal', 'ecosystem_signal', 'vision_signal',
                'llm_signal', 'whale_alert_signal'
            ]
            columns_sql = ", ".join(['trade_id', 'outcome'] + signature_signal_columns)
            placeholders_sql = ", ".join(["?"] * (2 + len(signature_signal_columns)))
            insert_signature_sql = f"INSERT INTO trade_signatures ({columns_sql}) VALUES ({placeholders_sql})"

            signature_params = (trade_id, outcome) + signals
            cursor.execute(insert_signature_sql, signature_params)

            # 2. Update the outcome in the original trade_log
            # We update outcome, exit_price (if provided), and pnl_percent (if provided)
            update_fields = ["outcome = ?"]
            update_params = [outcome]

            if exit_price is not None:
                update_fields.append("exit_price = ?")
                update_params.append(exit_price)

            if pnl_percent is not None:
                update_fields.append("pnl_percent = ?")
                update_params.append(pnl_percent)

            update_params.append(trade_id)

            update_log_sql = f"UPDATE trade_log SET {', '.join(update_fields)} WHERE trade_id = ?"
            cursor.execute(update_log_sql, tuple(update_params))

            # Commit transaction
            conn.commit()
            logger.info(f"Successfully closed trade {trade_id} as '{outcome}' and recorded its signature.")

        except sqlite3.Error as e:
            logger.error(f"Fallo en {__name__} durante la transacción de actualización de trade. Reversión. Error: {e}")
            conn.rollback()

    except sqlite3.Error as e:
        logger.error(f"Fallo de conexión de base de datos durante la actualización de trade: {e}")
    finally:
        conn.close()
    logger.debug(f"{__name__}.update_trade_outcome completed.")

def get_open_trades(symbol: str = None, db_file: str = None) -> list:
    """
    Retrieves currently open (PENDING) trades from the database.
    """
    database = db_file or DB_FILE
    query = "SELECT * FROM trade_log WHERE outcome = 'PENDING'"
    params = []
    
    if symbol:
        query += " AND symbol = ?"
        params.append(symbol)
        
    conn = sqlite3.connect(database)
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as e:
        logger.error(f"Error fetching open trades: {e}")
        return []
    finally:
        conn.close()
