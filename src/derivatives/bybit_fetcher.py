import requests
import pandas as pd
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

BASE_URL = "https://api.bybit.com"

def get_funding_rate_history(symbol: str = "BTCUSDT", limit: int = 200) -> List[Dict[str, Any]]:
    """
    Fetches historical funding rates from Bybit API v5.

    Args:
        symbol (str): The symbol to fetch data for (e.g., "BTCUSDT").
        limit (int): Number of records to fetch, max 200.

    Returns:
        A list of dictionaries, each with 'datetime' and 'value' keys, or an empty list on error.
    """
    endpoint = "/v5/market/funding/history"
    url = f"{BASE_URL}{endpoint}"
    params = {
        "category": "linear",
        "symbol": symbol,
        "limit": limit
    }

    try:
        logger.info(f"Fetching funding rate history for {symbol} from Bybit.")
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if data.get("retCode") != 0 or "result" not in data or "list" not in data["result"]:
            logger.error(f"Bybit API returned an error for funding rates: {data.get('retMsg', 'Unknown error')}")
            return []

        result_list = data["result"]["list"]
        if not result_list:
            logger.warning(f"No funding rate data returned from Bybit for {symbol}.")
            return []

        # Convert to the expected format: list of dicts with 'datetime' and 'value'
        formatted_data = [
            {
                'datetime': pd.to_datetime(int(item['fundingRateTimestamp']), unit='ms', utc=True),
                'value': float(item['fundingRate'])
            }
            for item in result_list
        ]

        logger.info(f"Successfully fetched and formatted {len(formatted_data)} funding rate records for {symbol}.")
        return formatted_data

    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching funding rates from Bybit: {e}", exc_info=True)
        return []
    except Exception as e:
        logger.error(f"An unexpected error occurred while processing funding rates: {e}", exc_info=True)
        return []

def get_open_interest_history(symbol: str = "BTCUSDT", interval: str = "1h", limit: int = 200) -> List[Dict[str, Any]]:
    """
    Fetches historical open interest from Bybit API v5.

    Args:
        symbol (str): The symbol to fetch data for (e.g., "BTCUSDT").
        interval (str): The time interval (e.g., "1h").
        limit (int): Number of records to fetch, max 200.

    Returns:
        A list of dictionaries, each with 'datetime' and 'value' keys, or an empty list on error.
    """
    endpoint = "/v5/market/open-interest"
    url = f"{BASE_URL}{endpoint}"
    params = {
        "category": "linear",
        "symbol": symbol,
        "intervalTime": interval,
        "limit": limit
    }

    try:
        logger.info(f"Fetching open interest history for {symbol} from Bybit.")
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if data.get("retCode") != 0 or "result" not in data or "list" not in data["result"]:
            logger.error(f"Bybit API returned an error for open interest: {data.get('retMsg', 'Unknown error')}")
            return []

        result_list = data["result"]["list"]
        if not result_list:
            logger.warning(f"No open interest data returned from Bybit for {symbol}.")
            return []

        # Convert to the expected format: list of dicts with 'datetime' and 'value'
        formatted_data = [
            {
                'datetime': pd.to_datetime(int(item['timestamp']), unit='ms', utc=True),
                'value': float(item['openInterest'])
            }
            for item in result_list
        ]

        logger.info(f"Successfully fetched and formatted {len(formatted_data)} open interest records for {symbol}.")
        return formatted_data

    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching open interest from Bybit: {e}", exc_info=True)
        return []
    except Exception as e:
        logger.error(f"An unexpected error occurred while processing open interest: {e}", exc_info=True)
        return []
