import logging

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

    def close_position(self, symbol: str) -> Position | None:
        """Cierra una posición y la devuelve para su registro."""
        if not self.has_open_position(symbol):
            logging.warning(f"Intento de cerrar una posición inexistente para {symbol}. Ignorando.")
            return None

        position = self._open_positions.pop(symbol)
        logging.info(f"Posición cerrada para {symbol}: {position}")
        return position

    def check_exit_conditions(self, symbol: str, current_price: float) -> str | None:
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
