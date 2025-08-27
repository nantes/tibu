import logging

logger = logging.getLogger(__name__)

def get_derivatives_signal(metrics: dict) -> int:
    """
    Generates a trading signal based on the full Avizor Protocol logic.
    """
    logger.debug(f"Executing {__name__}.get_derivatives_signal...")
    price_up = metrics.get('price_increased')
    price_down = metrics.get('price_decreased')
    oi_up = metrics.get('oi_increased')
    funding_positive = metrics.get('funding_rate_positive')
    funding_negative = metrics.get('funding_rate_negative')

    if any(v is None for v in [price_up, price_down, oi_up, funding_positive, funding_negative]):
        logger.warning("Derivatives metrics are incomplete. Returning NEUTRAL signal.")
        logger.debug(f"{__name__}.get_derivatives_signal completed. Result: 0")
        return 0

    result = 0
    if price_up and oi_up and funding_positive:
        logger.info("Derivatives signal: Price UP, OI UP, Funding POSITIVE -> SHORT (-1)")
        result = -1 # SELL
    elif price_down and oi_up and funding_negative:
        logger.info("Derivatives signal: Price DOWN, OI UP, Funding NEGATIVE -> LONG (1)")
        result = 1 # BUY

    logger.debug(f"{__name__}.get_derivatives_signal completed. Result: {result}")
    return result
