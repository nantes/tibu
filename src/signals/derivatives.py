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
