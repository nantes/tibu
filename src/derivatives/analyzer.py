import numpy as np

# Define thresholds for what is considered an "extreme" funding rate
EXTREME_FUNDING_RATE_THRESHOLD = 0.0005 # Santiment rates are not percentages

def analyze_derivatives_data(data: dict) -> dict:
    """
    Analyzes derivatives data from the unified Santiment response.
    """
    metrics = {
        'price_increased': None, 'price_decreased': None,
        'oi_increased': None,
        'funding_rate_positive': None, 'funding_rate_negative': None,
    }

    try:
        # 1. Analyze Price Change (from OHLCV data)
        ohlcv = data.get('ohlcv', [])
        if len(ohlcv) >= 2:
            latest_price_data = ohlcv[-1]
            # Use open and close of the last period to determine price direction
            if latest_price_data['open'] > 0:
                metrics['price_increased'] = latest_price_data['close'] > latest_price_data['open']
                metrics['price_decreased'] = latest_price_data['close'] < latest_price_data['open']

        # 2. Analyze Open Interest Change
        open_interest = data.get('open_interest', [])
        if len(open_interest) >= 2:
            latest_oi = open_interest[-1]['value']
            previous_oi = open_interest[-2]['value']
            metrics['oi_increased'] = latest_oi > previous_oi

        # 3. Analyze Funding Rate
        funding_rate_data = data.get('funding_rate', [])
        if funding_rate_data:
            # Santiment funding rates are aggregated, so just check the latest value
            latest_funding_rate = funding_rate_data[-1]['value']
            metrics['funding_rate_positive'] = latest_funding_rate > EXTREME_FUNDING_RATE_THRESHOLD
            metrics['funding_rate_negative'] = latest_funding_rate < -EXTREME_FUNDING_RATE_THRESHOLD

    except (TypeError, KeyError, IndexError) as e:
        print(f"Error analyzing derivatives data: {e}")

    return metrics

def get_derivatives_signal(metrics: dict) -> int:
    """
    Generates a trading signal based on the full Avizor Protocol logic.
    """
    price_up = metrics.get('price_increased')
    price_down = metrics.get('price_decreased')
    oi_up = metrics.get('oi_increased')
    funding_positive = metrics.get('funding_rate_positive')
    funding_negative = metrics.get('funding_rate_negative')

    if any(v is None for v in [price_up, price_down, oi_up, funding_positive, funding_negative]):
        return 0

    if price_up and oi_up and funding_positive:
        return -1 # SELL

    if price_down and oi_up and funding_negative:
        return 1 # BUY

    return 0
