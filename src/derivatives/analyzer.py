import logging

logger = logging.getLogger(__name__)

# Define thresholds for what is considered an "extreme" funding rate
EXTREME_FUNDING_RATE_THRESHOLD = 0.0005 # Santiment rates are not percentages

def analyze_derivatives_data(data: dict) -> dict:
    """
    Analyzes derivatives data from the unified Santiment response.
    """
    logger.debug(f"Executing {__name__}.analyze_derivatives_data...")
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
        logger.error(f"Fallo en {__name__} al analizar datos de derivados: {e}", exc_info=True)

    logger.debug(f"{__name__}.analyze_derivatives_data completed. Metrics: {metrics}")
    return metrics
