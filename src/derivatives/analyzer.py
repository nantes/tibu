# Define thresholds for what is considered an "extreme" funding rate
EXTREME_FUNDING_RATE_THRESHOLD = 0.075 # Corresponds to 0.075%

def analyze_derivatives_data(data: dict) -> dict:
    """
    Analyzes price change, open interest, and funding rate from the fetched data.

    :param data: The dictionary from the derivatives data fetcher.
    :return: A dictionary with calculated metrics.
    """
    metrics = {
        'price_increased': None,
        'price_decreased': None,
        'oi_increased': None,
        'funding_rate_positive': None,
        'funding_rate_negative': None,
    }

    # Check for price change
    last_price = data.get('last_trade_price')
    open_price = data.get('open_price_today')
    if last_price is not None and open_price is not None and open_price != 0:
        metrics['price_increased'] = last_price > open_price
        metrics['price_decreased'] = last_price < open_price

    # Check for Open Interest change
    latest_oi = data.get('latest_open_interest')
    previous_oi = data.get('previous_open_interest')
    if latest_oi is not None and previous_oi is not None:
        metrics['oi_increased'] = latest_oi > previous_oi

    # Check funding rate
    funding_rate = data.get('funding_rate')
    if funding_rate is not None:
        metrics['funding_rate_positive'] = funding_rate > EXTREME_FUNDING_RATE_THRESHOLD
        metrics['funding_rate_negative'] = funding_rate < -EXTREME_FUNDING_RATE_THRESHOLD

    return metrics

def get_derivatives_signal(metrics: dict) -> int:
    """
    Generates a trading signal based on the full Avizor Protocol logic.

    - SELL Signal (-1): Price UP, OI UP, and Funding Rate is extremely POSITIVE.
    - BUY Signal (1): Price DOWN, OI UP, and Funding Rate is extremely NEGATIVE.

    :param metrics: A dictionary with calculated metrics.
    :return: 1 for BUY, -1 for SELL, 0 for NEUTRAL.
    """
    price_up = metrics.get('price_increased')
    price_down = metrics.get('price_decreased')
    oi_up = metrics.get('oi_increased')
    funding_positive = metrics.get('funding_rate_positive')
    funding_negative = metrics.get('funding_rate_negative')

    # If any data is missing, we can't make a decision.
    if any(v is None for v in [price_up, oi_up, funding_positive]):
        return 0

    # Avizor Protocol Logic
    if price_up and oi_up and funding_positive:
        return -1 # SELL

    if price_down and oi_up and funding_negative:
        return 1 # BUY

    return 0
