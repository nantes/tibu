import sqlite3
import logging
from src.database.manager import DB_FILE
from src.trade_recorder.recorder import update_trade_outcome
from src.config.manager import ConfigManager

logger = logging.getLogger(__name__)

def check_and_update_trades(current_price: float, config_manager: ConfigManager):
    """
    Checks pending trades from the database, determines their outcome based on PnL,
    and updates the database. This function replaces the old CSV-based logic.

    :param current_price: The current market price of the asset being traded.
    :param config_manager: The configuration manager instance.
    """
    logger.debug(f"Executing {__name__}.check_and_update_trades...")
    stop_loss_pct = config_manager.get_stop_loss_pct()
    take_profit_pct = config_manager.get_take_profit_pct()

    if stop_loss_pct is None or take_profit_pct is None:
        logger.warning("Stop Loss or Take Profit not configured. Skipping trade updates.")
        logger.debug(f"{__name__}.check_and_update_trades completed due to missing SL/TP config.")
        return

    try:
        with sqlite3.connect(DB_FILE) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Fetch all pending trades
            cursor.execute("SELECT * FROM trade_log WHERE outcome = 'PENDING'")
            pending_trades = cursor.fetchall()

            if not pending_trades:
                logger.debug("No pending trades found to check.")
                logger.debug(f"{__name__}.check_and_update_trades completed.")
                return

            logger.info(f"Checking {len(pending_trades)} pending trade(s) against current price: {current_price}...")

            for trade in pending_trades:
                entry_price = trade['entry_price']
                if not isinstance(entry_price, (int, float)) or entry_price == 0:
                    logger.warning(f"Skipping trade {trade['trade_id']} due to invalid entry price: {entry_price}")
                    continue

                pnl_percent = ((current_price - entry_price) / entry_price)
                outcome = 'PENDING'

                if trade['decision'] == 'LONG':
                    if pnl_percent >= take_profit_pct:
                        outcome = 'WIN'
                    elif pnl_percent <= -stop_loss_pct:
                        outcome = 'LOSS'
                elif trade['decision'] == 'SHORT':
                    if -pnl_percent >= take_profit_pct:
                        outcome = 'WIN'
                    elif -pnl_percent <= -stop_loss_pct:
                        outcome = 'LOSS'

                if outcome != 'PENDING':
                    logger.info(f"Trade {trade['trade_id']} outcome determined: {outcome}. PnL: {pnl_percent:.2%}. Updating log.")
                    # This function now correctly handles updating the DB and creating the signature
                    update_trade_outcome(trade['trade_id'], outcome)

    except sqlite3.Error as e:
        logger.error(f"Database error while checking pending trades: {e}", exc_info=True)
    except Exception as e:
        logger.error(f"An unexpected error occurred in check_and_update_trades: {e}", exc_info=True)
    logger.debug(f"{__name__}.check_and_update_trades completed.")
