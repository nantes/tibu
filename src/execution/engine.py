import pandas as pd

def simulate_trade_outcome(decision: str, price_df: pd.DataFrame) -> str:
    """
    Simulates the outcome of a trade based on recent price movement.
    (This function remains unchanged)
    """
    if price_df.empty or len(price_df) < 2:
        return 'UNKNOWN' # Not enough data to determine outcome
    latest_close = price_df['Close'].iloc[-1]
    previous_close = price_df['Close'].iloc[-2]
    if decision == 'LONG': # Changed from EXECUTE_LONG for consistency
        return 'WIN' if latest_close > previous_close else 'LOSS'
    elif decision == 'SHORT': # Changed from EXECUTE_SHORT
        return 'WIN' if latest_close < previous_close else 'LOSS'
    else:
        return 'UNKNOWN'
