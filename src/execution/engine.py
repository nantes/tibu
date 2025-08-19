from collections import Counter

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
