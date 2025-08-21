def analyze_derivatives_data(data: dict) -> dict:
    """
    Analyzes price change and open interest change from the fetched data.

    :param data: The dictionary from the derivatives data fetcher.
    :return: A dictionary with calculated metrics: 'price_increased',
             'price_decreased', and 'oi_increased'.
    """
    metrics = {
        'price_increased': None,
        'price_decreased': None,
        'oi_increased': None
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

    return metrics

def get_derivatives_signal(metrics: dict) -> int:
    """
    Generates a trading signal based on the Avizor Protocol logic
    (adapted to not include Funding Rates).

    - SELL Signal (-1): Price is UP, and Open Interest is UP.
    - BUY Signal (1): Price is DOWN, and Open Interest is UP.

    :param metrics: A dictionary with calculated metrics.
    :return: 1 for BUY, -1 for SELL, 0 for NEUTRAL.
    """
    price_up = metrics.get('price_increased')
    price_down = metrics.get('price_decreased')
    oi_up = metrics.get('oi_increased')

    # If any data is missing, we can't make a decision.
    if price_up is None or oi_up is None:
        return 0

    # Avizor Protocol Logic
    if price_up and oi_up:
        # Price rises with more open positions: suggests longs are opening,
        # potentially over-leveraged market ripe for a fall.
        return -1 # SELL

    if price_down and oi_up:
        # Price falls with more open positions: suggests shorts are opening,
        # potentially over-leveraged market ripe for a squeeze.
        return 1 # BUY

    # No other conditions generate a signal in this model.
    return 0
