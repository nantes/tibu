import logging
from src.strategies.base import BaseStrategy
from src.signals.technical import get_technical_signal

logger = logging.getLogger(__name__)

class AnalysisEngine:
    """
    The analytical brain of the TIBURON-01 system.
    It delegates the decision-making process to a provided strategy.
    """
    def __init__(self, strategy: BaseStrategy):
        """
        Initializes the AnalysisEngine with a specific trading strategy.

        :param strategy: An object that conforms to the BaseStrategy interface.
        """
        logger.debug(f"Executing {__name__}.AnalysisEngine.__init__...")
        if not isinstance(strategy, BaseStrategy):
            raise TypeError("The provided strategy must be an instance of a class that inherits from BaseStrategy.")
        self.strategy = strategy
        logger.debug(f"{__name__}.AnalysisEngine.__init__ completed.")


    def analyze(self, market_data: dict, market_context=None) -> str:
        """
        Delegates the analysis to the strategy object.

        :param market_data: A dictionary containing all signal and market information.
        :param market_context: Optional context for multi-timeframe analysis.
        :return: A string signal ('LONG', 'SHORT', 'NEUTRAL') from the strategy.
        """
        logger.debug(f"Executing {__name__}.analyze...")
        result = self.strategy.analyze(market_data, market_context=market_context)
        logger.debug(f"{__name__}.analyze completed.")
        return result

    def get_technical_signal(self, context, params: dict = None) -> int:
        """
        Wrapper to call the technical signal generation function, passing dynamic parameters.
        This remains here as it's a utility function used by the main loop, not directly
        related to the final decision strategy.
        """
        logger.debug(f"Executing {__name__}.get_technical_signal...")
        # If no params are provided, they will be loaded from config within the function.
        result = get_technical_signal(context, params=params if params else {})
        logger.debug(f"{__name__}.get_technical_signal completed.")
        return result
