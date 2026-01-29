import logging
from typing import Dict

from src.microstructure.data_fetcher import get_order_book_depth
from src.microstructure.analyzer import LiquidityAnalyzer
from src.data.context import MarketDataContext

# Configure logging
logger = logging.getLogger(__name__)

def get_microstructure_signal(market_context: MarketDataContext, analyzer: LiquidityAnalyzer) -> int:
    """
    Generates a trading signal based on liquidity wall and VOI analysis.

    This is the main integration point for the "Abyssal Vision" sensor.
    It combines static Liquidity Wall analysis with dynamic Volume Order Imbalance (VOI).

    Args:
        market_context (MarketDataContext): The current market data context.
        analyzer (LiquidityAnalyzer): The persisted analyzer instance (required for VOI state).

    Returns:
        int: A trading signal (1 for BUY, -1 for SELL, 0 for NEUTRAL).
    """
    logger.debug("Executing get_microstructure_signal...")

    # 1. Get necessary data from context
    current_price = market_context.get_current_price()
    pair_symbol = market_context.get_pair_symbol()

    if not current_price or not pair_symbol:
        logger.warning("Could not determine current price or pair symbol from context. Skipping microstructure analysis.")
        return 0

    # 2. Fetch order book data
    logger.debug(f"Fetching order book depth for {pair_symbol}...")
    order_book = get_order_book_depth(pair=pair_symbol)

    if not order_book or not order_book.get('bids') or not order_book.get('asks'):
        logger.warning(f"Could not fetch valid order book for {pair_symbol}. Skipping microstructure analysis.")
        return 0

    # 3. Run Analysis
    try:
        # A. Liquidity Walls (Static Support/Resistance)
        wall_signal = analyzer.analyze_liquidity_walls(order_book, current_price)

        # B. Volume Order Imbalance (Dynamic Flow)
        voi_signal = analyzer.analyze_order_flow(order_book, current_price)

        # 4. Consensus Logic
        # Combine signals. If they agree (both 1 or both -1), the signal is reinforced (clamped to 1/-1).
        # If they conflict (1 and -1), they cancel out to 0.
        # If one is 0 and other is 1, result is 1.

        combined_signal = wall_signal + voi_signal

        # Clamp to range [-1, 1]
        final_signal = max(-1, min(1, combined_signal))

        logger.info(f"Microstructure Signals - Wall: {wall_signal}, VOI: {voi_signal} -> Combined: {final_signal}")

        return final_signal

    except Exception as e:
        logger.error(f"An error occurred during microstructure analysis: {e}", exc_info=True)
        return 0
