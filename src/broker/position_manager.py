import sqlite3
import logging
from src.database.manager import DB_FILE
from src.trade_recorder.recorder import update_trade_outcome
from src.config.manager import ConfigManager
from typing import Union


logger = logging.getLogger(__name__)


class Position:
    def __init__(self, symbol: str, side: str, entry_price: float, quantity: float, tp_price: float, sl_price: float):
        self.symbol = symbol
        self.side = side # 'LONG' or 'SHORT'
        self.entry_price = entry_price
        self.quantity = quantity
        self.tp_price = tp_price
        self.sl_price = sl_price
        logging.info(f"Nueva posición creada: {self}")

    def __repr__(self):
        return (f"Position(symbol={self.symbol}, side={self.side}, entry_price={self.entry_price}, "
                f"quantity={self.quantity}, tp={self.tp_price}, sl={self.sl_price})")

class PositionManager:
    def __init__(self):
        self._open_positions = {} # symbol -> Position
        logging.info("PositionManager inicializado.")

    def has_open_position(self, symbol: str) -> bool:
        """Verifica si ya existe una posición abierta para un símbolo."""
        return symbol in self._open_positions

    def open_position(self, symbol: str, side: str, entry_price: float, quantity: float, tp_price: float, sl_price: float) -> bool:
        """Abre una nueva posición si no existe una."""
        if self.has_open_position(symbol):
            logging.warning(f"Intento de abrir una posición para {symbol} cuando ya existe una. Ignorando.")
            return False

        position = Position(symbol, side, entry_price, quantity, tp_price, sl_price)
        self._open_positions[symbol] = position
        logging.info(f"Posición abierta para {symbol}.")
        return True

    def close_position(self, symbol: str) -> Union[Position, None]:
        """Cierra una posición y la devuelve para su registro."""
        if not self.has_open_position(symbol):
            logging.warning(f"Intento de cerrar una posición inexistente para {symbol}. Ignorando.")
            return None

        position = self._open_positions.pop(symbol)
        logging.info(f"Posición cerrada para {symbol}: {position}")
        return position

    def check_exit_conditions(self, symbol: str, current_price: float) -> Union[str, None]:
        """
        Verifica si el precio actual activa el TP o SL para una posición abierta.
        Devuelve 'TP', 'SL' o None.
        """
        if not self.has_open_position(symbol):
            return None

        position = self._open_positions[symbol]

        if position.side == 'LONG':
            if current_price >= position.tp_price:
                logging.info(f"Condición de Take Profit alcanzada para {symbol} en LONG a precio {current_price}")
                return 'TP'
            if current_price <= position.sl_price:
                logging.info(f"Condición de Stop Loss alcanzada para {symbol} en LONG a precio {current_price}")
                return 'SL'

        elif position.side == 'SHORT':
            if current_price <= position.tp_price:
                logging.info(f"Condición de Take Profit alcanzada para {symbol} en SHORT a precio {current_price}")
                return 'TP'
            if current_price >= position.sl_price:
                logging.info(f"Condición de Stop Loss alcanzada para {symbol} en SHORT a precio {current_price}")
                return 'SL'

        return None

def check_and_update_trades(current_price: float, config_manager: ConfigManager, symbol: str = None) -> bool:
    """
    Checks pending trades from the database, determines their outcome based on PnL,
    and updates the database. This function replaces the old CSV-based logic.

    :param current_price: The current market price of the asset being traded.
    :param config_manager: The configuration manager instance.
    :param symbol: Optional symbol to filter trades (e.g. 'BTCUSDT').
    :return: True if any trade status was updated (outcome determined), False otherwise.
    """
    logger.debug(f"Executing {__name__}.check_and_update_trades...")
    stop_loss_pct = config_manager.get_stop_loss_pct()
    take_profit_pct = config_manager.get_take_profit_pct()
    trades_updated = False

    if stop_loss_pct is None or take_profit_pct is None:
        logger.warning("Stop Loss or Take Profit not configured. Skipping trade updates.")
        logger.debug(f"{__name__}.check_and_update_trades completed due to missing SL/TP config.")
        return False

    try:
        with sqlite3.connect(DB_FILE) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Fetch all pending trades
            if symbol:
                cursor.execute("SELECT * FROM trade_log WHERE outcome = 'PENDING' AND symbol = ?", (symbol,))
            else:
                cursor.execute("SELECT * FROM trade_log WHERE outcome = 'PENDING'")

            pending_trades = cursor.fetchall()

            if not pending_trades:
                logger.debug(f"No pending trades found to check for symbol: {symbol or 'ALL'}.")
                logger.debug(f"{__name__}.check_and_update_trades completed.")
                return False

            logger.info(f"Checking {len(pending_trades)} pending trade(s) against current price: {current_price}...")

            for trade in pending_trades:
                entry_price = trade['entry_price']
                if not isinstance(entry_price, (int, float)) or entry_price == 0:
                    logger.warning(f"Skipping trade {trade['trade_id']} due to invalid entry price: {entry_price}")
                    continue

                # --- OUTCOME DETERMINATION ---
                outcome = 'PENDING'
                
                # Priority 1: Trade-specific SL/TP prices (Dynamic Risk / ATR)
                try:
                    specific_sl = trade['stop_loss']
                    specific_tp = trade['take_profit']
                except (IndexError, KeyError):
                    specific_sl = None
                    specific_tp = None
                
                if specific_sl and specific_tp and specific_sl > 0 and specific_tp > 0:
                    if trade['decision'] == 'LONG':
                        if current_price >= specific_tp: outcome = 'WIN'
                        elif current_price <= specific_sl: outcome = 'LOSS'
                    elif trade['decision'] == 'SHORT':
                        if current_price <= specific_tp: outcome = 'WIN'
                        elif current_price >= specific_sl: outcome = 'LOSS'
                
                # Priority 2: Global fixed percentages (Legacy Fallback)
                if outcome == 'PENDING':
                    pnl_percent = ((current_price - entry_price) / entry_price)
                    if trade['decision'] == 'LONG':
                        if pnl_percent >= take_profit_pct: outcome = 'WIN'
                        elif pnl_percent <= -stop_loss_pct: outcome = 'LOSS'
                    elif trade['decision'] == 'SHORT':
                        if -pnl_percent >= take_profit_pct: outcome = 'WIN'
                        elif -pnl_percent <= -stop_loss_pct: outcome = 'LOSS'

                if outcome != 'PENDING':
                    # Calculate realized PnL correctly based on direction
                    pnl_percent_actual = ((current_price - entry_price) / entry_price)
                    realized_pnl = pnl_percent_actual if trade['decision'] == 'LONG' else -pnl_percent_actual

                    logger.info(f"Trade {trade['trade_id']} outcome determined: {outcome}. PnL: {realized_pnl:.2%}. Updating log.")
                    # This function now correctly handles updating the DB and creating the signature
                    update_trade_outcome(trade['trade_id'], outcome, exit_price=current_price, pnl_percent=realized_pnl)
                    trades_updated = True

    except sqlite3.Error as e:
        logger.error(f"Database error while checking pending trades: {e}", exc_info=True)
    except Exception as e:
        logger.error(f"An unexpected error occurred in check_and_update_trades: {e}", exc_info=True)
    logger.debug(f"{__name__}.check_and_update_trades completed. Trades updated: {trades_updated}")
    return trades_updated
