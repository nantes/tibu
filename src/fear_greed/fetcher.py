import requests
import logging
from typing import Optional, List, Dict, Any
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

FNG_API_URL = "https://api.alternative.me/fng/"

@retry_with_backoff(retries=3)
def get_fear_and_greed_index() -> Optional[int]:
    """
    Fetches the latest Fear and Greed Index from alternative.me.

    Returns:
        Optional[int]: The Fear and Greed Index value (0-100), or None if an error occurs.
    """
    logger.debug("Fetching Fear and Greed Index...")
    try:
        response = requests.get(FNG_API_URL, timeout=10)
        response.raise_for_status()
        data = response.json()

        if "data" in data and len(data["data"]) > 0:
            fng_value_str = data["data"][0].get("value")
            if fng_value_str:
                fng_value = int(fng_value_str)
                logger.info(f"Successfully fetched Fear and Greed Index: {fng_value}")
                return fng_value
            else:
                logger.warning("'value' key not found in Fear and Greed API response data.")
                return None
        else:
            logger.warning("'data' array not found or empty in Fear and Greed API response.")
            return None

    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching Fear and Greed Index: {e}", exc_info=True)
        return None
    except (ValueError, KeyError, IndexError) as e:
        logger.error(f"Error parsing Fear and Greed Index response: {e}", exc_info=True)
        return None

@retry_with_backoff(retries=3)
def get_fear_and_greed_history(limit: int = 0) -> List[Dict[str, Any]]:
    """
    Fetches historical Fear and Greed Index data.

    Args:
        limit (int): The number of days to fetch. 0 means all available history.

    Returns:
        List[Dict[str, Any]]: A list of dictionaries containing 'timestamp' (int) and 'value' (int).
    """
    logger.debug(f"Fetching Fear and Greed Index history (limit={limit})...")
    try:
        params = {"limit": limit, "format": "json"}
        response = requests.get(FNG_API_URL, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        if "data" in data:
            history = []
            for item in data["data"]:
                try:
                    history.append({
                        "timestamp": int(item["timestamp"]),
                        "value": int(item["value"])
                    })
                except (ValueError, KeyError):
                    continue

            logger.info(f"Successfully fetched {len(history)} historical Fear and Greed data points.")
            return history
        else:
            logger.warning("'data' array not found in Fear and Greed history response.")
            return []

    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching Fear and Greed history: {e}", exc_info=True)
        return []
