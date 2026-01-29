import logging

logger = logging.getLogger(__name__)

def get_onchain_signal(metrics: dict) -> int:
    """
    Generates a signal based on netflow anomalies and whale activity.
    - SELL Signal (-1): Latest inflow is significantly higher than the average.
    - BUY Signal (1): Latest outflow is significantly higher (more negative) than the average.

    Whale Amplifier:
    - If significant whale activity is detected (Z-score > 2.0), the netflow threshold is lowered.
    """
    logger.debug(f"Executing {__name__}.get_onchain_signal...")

    # Netflow metrics
    latest = metrics.get('latest_netflow')
    mean = metrics.get('mean_netflow')
    std_dev = metrics.get('std_dev_netflow')

    # Whale metrics (default to 0 if None)
    z_whale_100k = metrics.get('z_score_whale_100k')
    z_whale_1m = metrics.get('z_score_whale_1m')

    # Handle potentially None values safely
    whale_z_scores = []
    if z_whale_100k is not None: whale_z_scores.append(z_whale_100k)
    if z_whale_1m is not None: whale_z_scores.append(z_whale_1m)

    max_whale_z = max(whale_z_scores) if whale_z_scores else 0.0

    if any(v is None for v in [latest, mean, std_dev]) or std_dev == 0:
        logger.warning("On-chain netflow metrics are incomplete or std_dev is zero. Returning NEUTRAL signal.")
        logger.debug(f"{__name__}.get_onchain_signal completed. Result: 0")
        return 0

    netflow_z_score = (latest - mean) / std_dev
    logger.info(f"On-chain netflow Z-score: {netflow_z_score:.2f}")

    # Determine threshold based on Whale Frenzy
    threshold = 1.5
    if max_whale_z > 2.0:
        logger.info(f"🐋 WHALE FRENZY DETECTED (Z={max_whale_z:.2f}). Amplifying signal (Threshold 1.5 -> 0.8).")
        threshold = 0.8
    else:
        logger.debug(f"Whale activity normal (Z={max_whale_z:.2f}). Threshold remains {threshold}.")

    result = 0
    if netflow_z_score > threshold:
        logger.info(f"On-chain signal: Netflow is significantly positive (>{threshold}) -> SHORT (-1)")
        result = -1 # SELL (Significant Inflow)
    elif netflow_z_score < -threshold:
        logger.info(f"On-chain signal: Netflow is significantly negative (<{-threshold}) -> LONG (1)")
        result = 1 # BUY (Significant Outflow)

    logger.debug(f"{__name__}.get_onchain_signal completed. Result: {result}")
    return result
