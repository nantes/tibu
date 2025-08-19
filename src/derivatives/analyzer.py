import pandas as pd

def get_derivatives_signal(metrics: dict) -> str:
    """
    Generates a trading signal based on derivatives metrics.
    Aims to detect crowded trades vulnerable to a squeeze.

    :param metrics: A dictionary with calculated metrics like 'avg_funding_rate' and 'oi_percent_change'.
    :return: 'BUY', 'SELL', or 'NEUTRAL' signal string.
    """
    avg_fr = metrics.get('avg_funding_rate')
    oi_change = metrics.get('oi_percent_change')

    if avg_fr is None or oi_change is None:
        return 'NEUTRAL'

    # High positive funding + high OI change suggests crowded longs (potential short squeeze target)
    if avg_fr > 0.001 and oi_change > 10:
        return 'SELL'

    # High negative funding + high OI change suggests crowded shorts (potential long squeeze target)
    elif avg_fr < -0.001 and oi_change > 10:
        return 'BUY'

    else:
        return 'NEUTRAL'

def analyze_derivatives_data(data: dict) -> dict:
    """
    Performs a basic analysis on derivatives data.

    :param data: A dictionary containing 'open_interest' and 'funding_rate' DataFrames.
    :return: A dictionary with calculated metrics. Returns an empty dict if input is invalid.
    """
    if not isinstance(data, dict) or 'open_interest' not in data or 'funding_rate' not in data:
        return {}

    metrics = {}
    oi_df = data['open_interest']
    fr_df = data['funding_rate']

    # 1. Analyze Open Interest
    if not oi_df.empty and len(oi_df) > 1:
        # Calculate percentage change from the start to the end of the period
        start_oi = oi_df['sumOpenInterest'].iloc[0]
        end_oi = oi_df['sumOpenInterest'].iloc[-1]
        if start_oi > 0:
            metrics['oi_percent_change'] = ((end_oi - start_oi) / start_oi) * 100

    # 2. Analyze Funding Rate
    if not fr_df.empty:
        # Calculate the average funding rate
        metrics['avg_funding_rate'] = fr_df['fundingRate'].mean()

    return metrics
