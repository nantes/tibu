from abc import ABC, abstractmethod

class BaseStrategy(ABC):
    """
    Abstract base class for all trading strategies.
    """
    @abstractmethod
    def analyze(self, market_data: dict, market_context=None) -> str:
        """
        Analyzes market data and returns a trading signal.

        :param market_data: A dictionary containing all signal and market information.
        :param market_context: Optional context for multi-timeframe analysis.
        :return: A string signal ('LONG', 'SHORT', 'NEUTRAL').
        """
        pass
