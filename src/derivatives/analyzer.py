import pandas as pd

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
