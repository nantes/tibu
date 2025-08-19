from collections import Counter
import pandas as pd

def simulate_trade_outcome(decision: str, price_df: pd.DataFrame) -> str:
    """
    Simulates the outcome of a trade based on recent price movement.

    :param decision: The trade decision ('EXECUTE_LONG' or 'EXECUTE_SHORT').
    :param price_df: DataFrame with historical price data, including 'Close'.
    :return: 'WIN' or 'LOSS'.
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
    Makes a final trading decision based on the confluence of signals from different layers.

    The rule is: execute a trade if at least 3 layers provide the same signal.

    :param signals: A list of signal strings (e.g., ['BUY', 'SELL', 'NEUTRAL']).
    :return: 'EXECUTE_LONG', 'EXECUTE_SHORT', or 'HOLD'.
    """
    if not signals:
        return 'HOLD'

    signal_counts = Counter(signals)

    buy_signals = signal_counts.get('BUY', 0)
    sell_signals = signal_counts.get('SELL', 0)

    # TIBURON-01 Confluence Rule: at least 3 signals must agree.
    CONFLUENCE_THRESHOLD = 3

    if buy_signals >= CONFLUENCE_THRESHOLD:
        return 'EXECUTE_LONG'
    elif sell_signals >= CONFLUENCE_THRESHOLD:
        return 'EXECUTE_SHORT'
    else:
        return 'HOLD'
