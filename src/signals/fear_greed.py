import logging
from typing import Optional

logger = logging.getLogger(__name__)

def get_fear_greed_signal(fng_value: Optional[int]) -> int:
    """
    Generates an aggression modifier signal based on the Fear and Greed Index.

    - Extreme Fear (< 20) -> +1 (High Aggressiveness)
    - Extreme Greed (> 80) -> -1 (Low Aggressiveness)
    - Neutral -> 0

    Args:
        fng_value (Optional[int]): The Fear and Greed Index value (0-100).

    Returns:
        int: The aggression signal (+1, 0, or -1).
    """
    if fng_value is None:
        logger.warning("Fear and Greed Index value is not available. Defaulting to neutral aggression.")
        return 0

    # The user defined thresholds are < 20 for fear and > 80 for greed.
    # These are inclusive of the extremes.
    FEAR_THRESHOLD = 20
    GREED_THRESHOLD = 80

    if fng_value < FEAR_THRESHOLD:
        logger.info(f"F&G Index ({fng_value}) indicates Extreme Fear. Setting aggression to HIGH (+1).")
        return 1
    elif fng_value > GREED_THRESHOLD:
        logger.info(f"F&G Index ({fng_value}) indicates Extreme Greed. Setting aggression to LOW (-1).")
        return -1
    else:
        logger.debug(f"F&G Index ({fng_value}) is in the neutral zone. Setting neutral aggression (0).")
        return 0
