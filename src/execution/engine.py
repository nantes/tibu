from collections import Counter
import pandas as pd
from ..config.manager import load_weights

def simulate_trade_outcome(decision: str, price_df: pd.DataFrame) -> str:
    """
    Simulates the outcome of a trade based on recent price movement.
    (This function remains unchanged)
    """
    if price_df.empty or len(price_df) < 2:
        return 'UNKNOWN' # Not enough data to determine outcome
    latest_close = price_df['Close'].iloc[-1]
    previous_close = price_df['Close'].iloc[-2]
    if decision == 'EXECUTE_LONG':
        return 'WIN' if latest_close > previous_close else 'LOSS'
    elif decision == 'EXECUTE_SHORT':
        return 'WIN' if latest_close < previous_close else 'LOSS'
    else:
        return 'UNKNOWN'

def make_decision(signals: list) -> str:
    """
    Makes a final trading decision based on a weighted score of signals from different layers.
    """
    if not signals or len(signals) != 5:
        return 'HOLD'

    weights = load_weights()
    # The order of signals from main.py is: Narrative, Technical, Sentiment, Derivatives, Microstructure
    signal_keys = [
        "signal_narrative", "signal_technical", "signal_sentiment",
        "signal_derivatives", "signal_microstructure"
    ]

    score = 0.0
    for i, signal in enumerate(signals):
        key = signal_keys[i]
        weight = weights.get(key, 1.0) # Default to 1.0 if key is missing
        if signal == 'BUY':
            score += weight
        elif signal == 'SELL':
            score -= weight

    # Define the threshold for making a decision.
    # A score of 2.5 is equivalent to ~3 layers with weight 1.0 agreeing,
    # or 2 layers with higher weights.
    DECISION_THRESHOLD = 2.5

    if score >= DECISION_THRESHOLD:
        return 'EXECUTE_LONG'
    elif score <= -DECISION_THRESHOLD:
        return 'EXECUTE_SHORT'
    else:
        return 'HOLD'
