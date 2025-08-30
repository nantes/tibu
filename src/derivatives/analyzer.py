import logging
import numpy as np

logger = logging.getLogger(__name__)

def analyze_derivatives_data(data: dict) -> dict:
    """
    Analyzes derivatives data from the unified Santiment response.
    It now calculates statistical thresholds for the funding rate to identify
    extreme conditions according to the Avizor Protocol.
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
            if latest_price_data['open'] is not None and latest_price_data['close'] is not None:
                metrics['price_increased'] = latest_price_data['close'] > latest_price_data['open']
                metrics['price_decreased'] = latest_price_data['close'] < latest_price_data['open']

        # 2. Analyze Open Interest Change
        open_interest = data.get('open_interest', [])
        if len(open_interest) >= 2:
            latest_oi = open_interest[-1]['value']
            previous_oi = open_interest[-2]['value']
            metrics['oi_increased'] = latest_oi > previous_oi

        # 3. Analyze Funding Rate with Statistical Thresholds
        funding_rate_data = data.get('funding_rate', [])
        # Need at least a few data points to calculate a meaningful std dev
        if len(funding_rate_data) > 10:
            historical_rates = [item['value'] for item in funding_rate_data]
            latest_funding_rate = historical_rates[-1]

            # Calculate statistical measures
            mean_fr = np.mean(historical_rates)
            std_dev_fr = np.std(historical_rates)

            # Define dynamic thresholds
            upper_threshold = mean_fr + (2 * std_dev_fr)
            lower_threshold = mean_fr - (2 * std_dev_fr)

            logger.info(f"Funding Rate Analysis: Latest={latest_funding_rate:.6f}, Mean={mean_fr:.6f}, StdDev={std_dev_fr:.6f}")
            logger.info(f"Funding Rate Thresholds: Upper={upper_threshold:.6f}, Lower={lower_threshold:.6f}")

            metrics['funding_rate_positive'] = latest_funding_rate > upper_threshold
            metrics['funding_rate_negative'] = latest_funding_rate < lower_threshold
        else:
            logger.warning(f"Not enough funding rate data to perform statistical analysis. Found {len(funding_rate_data)} points.")


    except (TypeError, KeyError, IndexError) as e:
        logger.error(f"Fallo en {__name__} al analizar datos de derivados: {e}", exc_info=True)

    logger.debug(f"{__name__}.analyze_derivatives_data completed. Metrics: {metrics}")
    return metrics
