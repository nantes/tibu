import numpy as np
import pandas as pd

def analyze_onchain_data(data: dict, window: int = 14) -> dict:
    """
    Analyzes on-chain data from the unified Santiment response.
    Calculates the netflow and looks for anomalies.
    """
    metrics = {
        'latest_netflow': None,
        'mean_netflow': None,
        'std_dev_netflow': None,
    }
    try:
        inflow_df = pd.DataFrame(data.get('exchange_inflow', []))
        outflow_df = pd.DataFrame(data.get('exchange_outflow', []))

        if inflow_df.empty or outflow_df.empty:
            return {}

        # Merge the dataframes on datetime
        df = pd.merge(inflow_df, outflow_df, on='datetime', suffixes=('_in', '_out'))
        df['netflow'] = df['value_in'] - df['value_out']

        if len(df) < window:
            return {}

        # Calculate anomalies on the netflow
        latest_value = df['netflow'].iloc[-1]
        historical_values = df['netflow'].iloc[-window-1:-1]

        mean = np.mean(historical_values)
        std_dev = np.std(historical_values)

        metrics['latest_netflow'] = latest_value
        metrics['mean_netflow'] = mean
        metrics['std_dev_netflow'] = std_dev

    except (TypeError, KeyError, IndexError, pd.errors.EmptyDataError) as e:
        print(f"Error analyzing on-chain data: {e}")

    return metrics

def get_onchain_signal(metrics: dict) -> int:
    """
    Generates a signal based on netflow anomalies.
    - SELL Signal (-1): Latest inflow is significantly higher than the average.
    - BUY Signal (1): Latest outflow is significantly higher (more negative) than the average.
    """
    latest = metrics.get('latest_netflow')
    mean = metrics.get('mean_netflow')
    std_dev = metrics.get('std_dev_netflow')

    if any(v is None for v in [latest, mean, std_dev]) or std_dev == 0:
        return 0

    if latest > 0 and latest > (mean + 1.5 * std_dev):
        return -1 # SELL (Significant Inflow)

    if latest < 0 and latest < (mean - 1.5 * std_dev):
        return 1 # BUY (Significant Outflow)

    return 0
