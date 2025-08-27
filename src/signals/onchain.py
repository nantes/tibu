import logging

logger = logging.getLogger(__name__)

def get_onchain_signal(metrics: dict) -> int:
    """
    Generates a signal based on netflow anomalies.
    - SELL Signal (-1): Latest inflow is significantly higher than the average.
    - BUY Signal (1): Latest outflow is significantly higher (more negative) than the average.
    """
    logger.debug(f"Executing {__name__}.get_onchain_signal...")
    latest = metrics.get('latest_netflow')
    mean = metrics.get('mean_netflow')
    std_dev = metrics.get('std_dev_netflow')

    if any(v is None for v in [latest, mean, std_dev]) or std_dev == 0:
        logger.warning("On-chain metrics are incomplete or std_dev is zero. Returning NEUTRAL signal.")
        logger.debug(f"{__name__}.get_onchain_signal completed. Result: 0")
        return 0

    z_score = (latest - mean) / std_dev
    logger.info(f"On-chain netflow Z-score: {z_score:.2f}")

    result = 0
    if z_score > 1.5:
        logger.info("On-chain signal: Netflow is significantly positive -> SHORT (-1)")
        result = -1 # SELL (Significant Inflow)
    elif z_score < -1.5:
        logger.info("On-chain signal: Netflow is significantly negative -> LONG (1)")
        result = 1 # BUY (Significant Outflow)

    logger.debug(f"{__name__}.get_onchain_signal completed. Result: {result}")
    return result
