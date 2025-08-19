import pandas as pd
from .recorder import DEFAULT_LOG_FILE_PATH, HEADER

def analyze_performance(filepath: str = DEFAULT_LOG_FILE_PATH) -> dict:
    """
    Analyzes the performance from a trade log file.

    :param filepath: The path to the trade log CSV file.
    :return: A dictionary containing performance metrics.
    """
    try:
        df = pd.read_csv(filepath)
    except FileNotFoundError:
        return {'total_trades': 0, 'win_rate': 0, 'win_rate_by_layer': {}}

    if df.empty:
        return {'total_trades': 0, 'win_rate': 0, 'win_rate_by_layer': {}}

    total_trades = len(df)
    wins = len(df[df['outcome'] == 'WIN'])
    win_rate = (wins / total_trades) * 100 if total_trades > 0 else 0

    win_rate_by_layer = {}
    # The signal columns start from the 4th column (index 3)
    signal_columns = HEADER[3:]

    for col_name in signal_columns:
        # Filter for trades where this layer gave a non-NEUTRAL signal
        active_trades = df[df[col_name] != 'NEUTRAL']
        if not active_trades.empty:
            layer_wins = len(active_trades[active_trades['outcome'] == 'WIN'])
            layer_total = len(active_trades)
            layer_win_rate = (layer_wins / layer_total) * 100 if layer_total > 0 else 0
            win_rate_by_layer[col_name] = {'win_rate': round(layer_win_rate, 2), 'trades': layer_total}
        else:
            win_rate_by_layer[col_name] = {'win_rate': 0, 'trades': 0}


    return {
        'total_trades': total_trades,
        'win_rate': round(win_rate, 2),
        'win_rate_by_layer': win_rate_by_layer
    }
