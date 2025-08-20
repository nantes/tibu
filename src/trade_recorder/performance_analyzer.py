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
    # The signal columns are now standardized
    signal_columns = ['narrative', 'technical', 'sentiment', 'derivatives', 'microstructure']

    for col_name in signal_columns:
        if col_name not in df.columns:
            continue

        # Ensure the column is numeric and filter for non-NEUTRAL (0) signals
        df[col_name] = pd.to_numeric(df[col_name], errors='coerce').fillna(0)
        active_trades = df[df[col_name] != 0]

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
