import logging
from typing import Dict

from src.microstructure.data_fetcher import get_order_book_depth
from src.microstructure.analyzer import LiquidityAnalyzer
from src.data.context import MarketDataContext

# Configure logging
logger = logging.getLogger(__name__)

def get_microstructure_signal(market_context: MarketDataContext, config: Dict) -> int:
    """
    Generates a trading signal based on liquidity wall analysis from the order book.

    This is the main integration point for the "Abyssal Vision" sensor.

    Args:
        market_context (MarketDataContext): The current market data context, used to get the
                                            current price and pair symbol.
        config (Dict): A configuration dictionary, expected to contain parameters for the
                       LiquidityAnalyzer, such as 'std_dev_multiplier' and 'proximity_percent'.

    Returns:
        int: A trading signal (1 for BUY, -1 for SELL, 0 for NEUTRAL).
    """
    logger.debug("Executing get_microstructure_signal...")

    # 1. Get necessary data from context
    current_price = market_context.get_current_price()
    pair_symbol = market_context.get_pair_symbol() # Assuming a method like this exists

    if not current_price or not pair_symbol:
        logger.warning("Could not determine current price or pair symbol from context. Skipping microstructure analysis.")
        return 0

    # 2. Fetch order book data
    logger.debug(f"Fetching order book depth for {pair_symbol}...")
    order_book = get_order_book_depth(pair=pair_symbol)

    if not order_book or not order_book.get('bids') or not order_book.get('asks'):
        logger.warning(f"Could not fetch valid order book for {pair_symbol}. Skipping microstructure analysis.")
        return 0

    # 3. Initialize and run the analyzer
    try:
        analyzer = LiquidityAnalyzer(
            std_dev_multiplier=config.get('std_dev_multiplier', 2.5),
            proximity_percent=config.get('proximity_percent', 0.05)
        )
        signal = analyzer.analyze_liquidity_walls(order_book, current_price)
        logger.info(f"Microstructure signal generated: {signal}")
        logger.debug("get_microstructure_signal completed successfully.")
        return signal
    except Exception as e:
        logger.error(f"An error occurred during liquidity analysis: {e}", exc_info=True)
        return 0
