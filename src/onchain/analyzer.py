import numpy as np

def analyze_netflow_data(netflow_data: list, window: int = 14) -> dict:
    """
    Analyzes the historical netflow data to find anomalies.

    :param netflow_data: A list of daily netflow data points from the fetcher.
    :param window: The lookback window for calculating mean and std dev.
    :return: A dictionary with the latest netflow value, the mean, and the std dev.
    """
    if len(netflow_data) < window:
        return {} # Not enough data to analyze

    try:
        # Extract just the netflow values
        values = [point['v'] for point in netflow_data]

        # Get the most recent value and the historical data for analysis
        latest_value = values[-1]
        historical_values = values[-window-1:-1] # Use data prior to the latest value

        mean = np.mean(historical_values)
        std_dev = np.std(historical_values)

        return {
            'latest_netflow': latest_value,
            'mean_netflow': mean,
            'std_dev_netflow': std_dev
        }
    except (TypeError, KeyError, IndexError) as e:
        print(f"Error analyzing netflow data: {e}")
        return {}

def get_onchain_signal(metrics: dict) -> int:
    """
    Generates a signal based on netflow anomalies.

    - SELL Signal (-1): Latest inflow is significantly higher than the average.
    - BUY Signal (1): Latest outflow is significantly higher (more negative) than the average.

    :param metrics: A dictionary with calculated netflow metrics.
    :return: 1 for BUY, -1 for SELL, 0 for NEUTRAL.
    """
    latest = metrics.get('latest_netflow')
    mean = metrics.get('mean_netflow')
    std_dev = metrics.get('std_dev_netflow')

    if any(v is None for v in [latest, mean, std_dev]) or std_dev == 0:
        return 0

    # Check for significant net INFLOW (potentially bearish)
    # Is the latest inflow more than 1.5 standard deviations above the mean?
    if latest > 0 and latest > (mean + 1.5 * std_dev):
        return -1 # SELL

    # Check for significant net OUTFLOW (potentially bullish)
    # Is the latest outflow more than 1.5 standard deviations below the mean?
    if latest < 0 and latest < (mean - 1.5 * std_dev):
        return 1 # BUY

    return 0 # NEUTRAL
