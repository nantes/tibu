import sqlite3
import logging
from datetime import datetime, timezone
from src.database.manager import DB_FILE

logger = logging.getLogger(__name__)

def record_trade(decision: str, outcome: str, entry_price: float, quantity: float, signals: list, market_regime: str, db_file: str = None) -> int:
    """
    Records a trade decision and its outcome to the database.

    :param db_file: Optional path to a specific database file for recording.
    :param decision: The final trade decision (e.g., 'LONG', 'SHORT').
    :param outcome: The outcome of the trade ('PENDING', 'WIN', 'LOSS').
    :param entry_price: The price at which the trade was entered.
    :param quantity: The quantity of the asset traded.
    :param signals: The list of signals from all layers in order:
                    [technical, sentiment, derivatives, onchain, volatility].
    :param market_regime: The detected market regime at the time of the trade.
    :return: The ID of the newly recorded trade.
    """
    logger.debug(f"Executing {__name__}.record_trade...")
    timestamp = datetime.now(timezone.utc).isoformat()

    # Unpack signals safely
    try:
        technical, sentiment, derivatives, onchain, volatility = signals
    except ValueError:
        # Handle cases where the signals list might not have the expected number of items
        logger.error(f"Incorrect number of signals provided. Expected 5, got {len(signals)}. Recording as NULLs.")
        technical, sentiment, derivatives, onchain, volatility = [None] * 5

    sql = """
        INSERT INTO trade_log (
            timestamp, decision, outcome, entry_price, quantity, market_regime,
            technical, sentiment, derivatives, onchain, volatility
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    params = (
        timestamp, decision, outcome, entry_price, quantity, market_regime,
        technical, sentiment, derivatives, onchain, volatility
    )

    database = db_file or DB_FILE

    try:
        with sqlite3.connect(database) as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            conn.commit()
            trade_id = cursor.lastrowid
            logger.info(f"Successfully recorded trade {trade_id} to database.")
            logger.debug(f"{__name__}.record_trade completed. Trade ID: {trade_id}")
            return trade_id
    except sqlite3.Error as e:
        logger.error(f"Fallo en {__name__} al escribir en el log de trades: {e}")
        logger.debug(f"{__name__}.record_trade completed with error.")
        return -1


def update_trade_outcome(trade_id: int, outcome: str, db_file: str = None):
    """
    Updates the outcome of a trade and records its signature for learning.

    :param trade_id: The ID of the trade to update.
    :param outcome: The final outcome of the trade ('WIN', 'LOSS').
    :param db_file: Optional path to a specific database file.
    """
    logger.debug(f"Executing {__name__}.update_trade_outcome for trade_id {trade_id}...")
    if outcome not in ['WIN', 'LOSS']:
        logger.error(f"Invalid outcome '{outcome}' for trade update. Must be 'WIN' or 'LOSS'.")
        logger.debug(f"{__name__}.update_trade_outcome completed early: invalid outcome.")
        return

    get_signals_sql = "SELECT technical, sentiment, derivatives, onchain, volatility FROM trade_log WHERE trade_id = ?"
    database = db_file or DB_FILE

    try:
        with sqlite3.connect(database) as conn:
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
                insert_signature_sql = """
                    INSERT INTO trade_signatures (trade_id, outcome, technical_signal, sentiment_signal, derivatives_signal, onchain_signal, volatility_value)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """
                # outcome from param, the rest from the signals tuple
                signature_params = (trade_id, outcome) + signals
                cursor.execute(insert_signature_sql, signature_params)

                # 2. Update the outcome in the original trade_log
                update_log_sql = "UPDATE trade_log SET outcome = ? WHERE trade_id = ?"
                cursor.execute(update_log_sql, (outcome, trade_id))

                # Commit transaction
                conn.commit()
                logger.info(f"Successfully closed trade {trade_id} as '{outcome}' and recorded its signature.")

            except sqlite3.Error as e:
                logger.error(f"Fallo en {__name__} durante la transacción de actualización de trade. Reversión. Error: {e}")
                conn.rollback()

    except sqlite3.Error as e:
        logger.error(f"Fallo de conexión de base de datos durante la actualización de trade: {e}")
    logger.debug(f"{__name__}.update_trade_outcome completed.")
