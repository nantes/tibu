import numpy as np
import pandas as pd
import logging

logger = logging.getLogger(__name__)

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
        logger.error(f"Error analyzing on-chain data: {e}", exc_info=True)

    return metrics
