import os
import requests
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

BASE_URL = "https://open-api-v4.coinglass.com/api/futures"
API_KEY_ENV = "COINGLASS_API_KEY"

def _make_api_request(endpoint: str, params: dict) -> list:
    """
    Makes a request to a specific Coinglass API endpoint.
    """
    api_key = os.getenv(API_KEY_ENV)
    if not api_key:
        logger.error(f"{API_KEY_ENV} not found in environment variables.")
        return []

    headers = {
        "accept": "application/json",
        "CG-API-KEY": api_key
    }

    url = f"{BASE_URL}/{endpoint}"
    logger.info(f"Requesting data from Coinglass: {url} with params: {params}")

    try:
        response = requests.get(url, headers=headers, params=params, timeout=20)
        response.raise_for_status()  # Raises an exception for 4XX/5XX errors

        response_data = response.json()
        if response_data.get("code") != "0" or not response_data.get("success"):
            logger.error(f"Coinglass API returned an error: {response_data.get('msg', 'Unknown error')}")
            return []

        return response_data.get("data", [])

    except requests.exceptions.RequestException as e:
        logger.error(f"Error making request to Coinglass API: {e}", exc_info=True)
        return []
    except Exception as e:
        logger.error(f"An unexpected error occurred during Coinglass API request: {e}", exc_info=True)
        return []

def get_coinglass_derivatives_data(symbol: str) -> dict:
    """
    Fetches historical funding rate and open interest from Coinglass API.
    """
    logger.debug(f"Executing {__name__}.get_coinglass_derivatives_data for symbol: {symbol}...")

    # Coinglass uses uppercase symbols
    symbol_upper = symbol.upper()

    # Fetch data for the last 30 days, interval 8h
    params = {
        "symbol": symbol_upper,
        "interval": "h8",
        "limit": 90  # 3 data points per day * 30 days = 90
    }

    # Fetch funding rate data
    fr_data_raw = _make_api_request("funding-rate/history", params)

    # Fetch open interest data
    oi_data_raw = _make_api_request("open-interest/history", params)

    # The analyzer expects a specific format, let's adapt to it.
    # It expects a list of dicts with a 'value' key.
    # Coinglass provides 'close' for the funding rate and open interest value.

    funding_rate_history = [
        {'datetime': item['time'], 'value': float(item['close'])}
        for item in fr_data_raw
    ]

    open_interest_history = [
        {'datetime': item['time'], 'value': float(item['close'])}
        for item in oi_data_raw
    ]

    derivatives_data = {
        "funding_rate": funding_rate_history,
        "open_interest": open_interest_history
    }

    logger.info(f"Successfully fetched {len(funding_rate_history)} funding rate points and {len(open_interest_history)} open interest points from Coinglass.")
    logger.debug(f"{__name__}.get_coinglass_derivatives_data completed.")

    return derivatives_data
