from abc import ABC, abstractmethod
from typing import Dict

class BaseBroker(ABC):
    """
    Clase base abstracta para los conectores de brokers.
    Define la interfaz común que todos los conectores de brokers deben implementar.
    """

    @abstractmethod
    def get_usdt_balance(self) -> float:
        """
        Recupera el saldo de USDT disponible en la cuenta.
        :return: El saldo de USDT disponible como un float.
        """
        pass

    @abstractmethod
    def place_order(self, symbol: str, side: str, order_type: str, quantity: float, price: float = None) -> Dict:
        """
        Coloca una orden estándar en el exchange.

        :param symbol: El símbolo de trading (ej. 'BTCUSDT').
        :param side: 'BUY' o 'SELL'.
        :param order_type: 'MARKET' o 'LIMIT'.
        :param quantity: La cantidad a operar.
        :param price: El precio de la orden (opcional, usado en simulación o órdenes LIMIT).
        :return: Un diccionario con la respuesta de la API.
        """
        pass

    @abstractmethod
    def place_sl_tp_order(self, symbol: str, side: str, quantity: float, stop_price: float, order_type: str) -> Dict:
        """
        Coloca una orden de Stop Loss o Take Profit.

        :param symbol: El símbolo de trading (ej. 'BTCUSDT').
        :param side: 'BUY' o 'SELL'.
        :param quantity: La cantidad a operar.
        :param stop_price: El precio al que se debe activar la orden.
        :param order_type: El tipo de orden, ej. 'STOP_LOSS_MARKET' o 'TAKE_PROFIT_MARKET'.
        :return: Un diccionario con la respuesta de la API.
        """
        pass

    @abstractmethod
    def close_position(self, symbol: str) -> Dict:
        """
        Cierra completamente la posición para el símbolo dado.
        En Spot: Vende todo el saldo disponible.
        En Futuros: Cierra la posición larga/corta.
        """
        pass
