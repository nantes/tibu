import pandas as pd
import logging

logger = logging.getLogger(__name__)

def simulate_trade_outcome(decision: str, price_df: pd.DataFrame) -> str:
    """
    Simulates the outcome of a trade based on recent price movement.
    (This function remains unchanged)
    """
    logger.debug(f"Executing {__name__}.simulate_trade_outcome...")
    if price_df.empty or len(price_df) < 2:
        logger.warning("Not enough data to simulate trade outcome.")
        logger.debug(f"{__name__}.simulate_trade_outcome completed. Result: UNKNOWN")
        return 'UNKNOWN' # Not enough data to determine outcome

    latest_close = price_df['Close'].iloc[-1]
    previous_close = price_df['Close'].iloc[-2]

    if decision == 'LONG': # Changed from EXECUTE_LONG for consistency
        result = 'WIN' if latest_close > previous_close else 'LOSS'
    elif decision == 'SHORT': # Changed from EXECUTE_SHORT
        result = 'WIN' if latest_close < previous_close else 'LOSS'
    else:
        result = 'UNKNOWN'

    logger.debug(f"{__name__}.simulate_trade_outcome completed. Result: {result}")
    return result
