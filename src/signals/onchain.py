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
