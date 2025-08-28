import os
import requests
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

BASE_URL = "https://open-api-v4.coinglass.com/api/futures"

def _make_api_request(endpoint: str, api_key: str, params: dict) -> list:
    """
    Makes a request to a specific Coinglass API endpoint.
    """
    if not api_key:
        # This check is redundant if the pre-flight check in main works, but good for defense-in-depth
        logger.error("Coinglass API key was not provided to _make_api_request.")
        return []

    headers = {
        "accept": "application/json",
        "CG-API-KEY": api_key
    }

    url = f"{BASE_URL}/{endpoint}"
    logger.info(f"Requesting data from Coinglass: {url} with params: {params}")

    try:
        response = requests.get(url, headers=headers, params=params, timeout=20)
        response.raise_for_status()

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

def get_coinglass_derivatives_data(symbol: str, api_key: str) -> dict:
    """
    Fetches historical funding rate and open interest from Coinglass API.
    """
    logger.debug(f"Executing {__name__}.get_coinglass_derivatives_data for symbol: {symbol}...")

    symbol_upper = symbol.upper()

    params = {
        "symbol": symbol_upper,
        "interval": "h8",
        "limit": 90
    }

    fr_data_raw = _make_api_request("funding-rate/history", api_key, params)
    oi_data_raw = _make_api_request("open-interest/history", api_key, params)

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
