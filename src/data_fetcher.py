import os
import san
import logging
from datetime import datetime, timedelta, timezone
from san.error import SanError
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

def _get_api_key() -> Optional[str]:
    """Checks for and returns the Santiment API key."""
    api_key = os.getenv("SANTIMENT_API_KEY")
    if not api_key:
        logger.warning("SANTIMENT_API_KEY not found. Fetching data from Santiment will fail.")
    return api_key

def fetch_ohlcv(slug: str, from_date_str: str, to_date_str: str) -> List[Dict[str, Any]]:
    """
    Fetches critical OHLCV data from Santiment. This is a high-priority function.
    Failure to fetch this data is considered a critical error.
    """
    if not _get_api_key():
        return []

    query = f"""
    {{
      ohlc(
          slug: "{slug}",
          from: "{from_date_str}",
          to: "{to_date_str}",
          interval: "1d"
      ) {{
        datetime
        openPriceUsd
        highPriceUsd
        lowPriceUsd
        closePriceUsd
      }}
    }}
    """
    try:
        logger.info(f"Fetching CRITICAL metric: OHLCV for {slug}...")
        response = san.graphql.execute_gql(query)
        ohlc_data = response.get('ohlc', [])
        if not ohlc_data:
            logger.critical(f"CRITICAL: OHLCV data for {slug} is empty or null from API.")
            return []

        logger.info("Successfully fetched OHLCV data.")
        return [
            {
                'datetime': item['datetime'],
                'open': item.get('openPriceUsd'),
                'high': item.get('highPriceUsd'),
                'low': item.get('lowPriceUsd'),
                'close': item.get('closePriceUsd')
            }
            for item in ohlc_data if item is not None
        ]
    except SanError as e:
        logger.critical(f"CRITICAL: Could not fetch OHLCV for {slug}. Aborting cycle. Reason: {e}", exc_info=True)
        return []
    except Exception as e:
        logger.critical(f"CRITICAL: An unexpected error occurred while fetching OHLCV for {slug}: {e}", exc_info=True)
        return []

def _fetch_secondary_metric(metric_name: str, slug: str, from_date_str: str, to_date_str: str, interval: str = "1d") -> List[Dict[str, Any]]:
    """
    Generic helper to fetch a single secondary metric from Santiment.
    Failures are logged as warnings and do not stop the execution flow.
    """
    if not _get_api_key():
        return []

    query = f"""
    {{
      getMetric(metric: "{metric_name}") {{
        timeseriesData(
          slug: "{slug}",
          from: "{from_date_str}",
          to: "{to_date_str}",
          interval: "{interval}"
        ) {{
          datetime
          value
        }}
      }}
    }}
    """
    try:
        logger.info(f"Fetching Santiment metric: {metric_name} for {slug}...")
        response = san.graphql.execute_gql(query)
        data = response.get('getMetric', {}).get('timeseriesData', [])
        logger.info(f"Successfully fetched {metric_name}.")
        return data
    except SanError as e:
        logger.warning(f"WARNING: Could not fetch Santiment metric '{metric_name}' for {slug}. Reason: {e}. Proceeding without it.")
        return []
    except Exception as e:
        logger.error(f"An unexpected error occurred while fetching metric '{metric_name}': {e}", exc_info=True)
        logger.warning(f"Proceeding without '{metric_name}' data.")
        return []

def get_all_metrics(slug: str) -> Dict[str, List[Dict[str, Any]]]:
    """
    Fetches all non-derivatives metrics for a given asset from the Santiment API
    using multiple, isolated queries for resilience.
    """
    logger.debug(f"Executing resilient {__name__}.get_all_metrics for slug: {slug}...")

    to_date = datetime.now(timezone.utc)
    from_date_60d_str = (to_date - timedelta(days=60)).isoformat().replace('+00:00', 'Z')
    from_date_30d_str = (to_date - timedelta(days=30)).isoformat().replace('+00:00', 'Z')
    from_date_2d_str = (to_date - timedelta(days=2)).isoformat().replace('+00:00', 'Z')
    to_date_str = to_date.isoformat().replace('+00:00', 'Z')

    # 1. Fetch critical OHLCV data first. Failure here stops the process.
    ohlcv_data = fetch_ohlcv(slug, from_date_60d_str, to_date_str)
    if not ohlcv_data:
        logger.critical(f"Halting data collection for {slug} due to failure in fetching critical OHLCV data.")
        return {}

    # 2. Fetch secondary metrics with graceful degradation.
    parsed_data = {
        "ohlcv": ohlcv_data,
        "social_volume": _fetch_secondary_metric("social_volume_total", slug, from_date_2d_str, to_date_str),
        "sentiment_balance": _fetch_secondary_metric("sentiment_balance_total", slug, from_date_2d_str, to_date_str),
        "exchange_inflow": _fetch_secondary_metric("exchange_inflow", slug, from_date_30d_str, to_date_str),
        "exchange_outflow": _fetch_secondary_metric("exchange_outflow", slug, from_date_30d_str, to_date_str),
    }

    logger.debug(f"{__name__}.get_all_metrics completed for {slug}.")
    return parsed_data

def get_latest_ohlcv(slug: str) -> list:
    """
    Fetches the latest OHLCV data for a given asset from the Santiment API.
    It queries the last 2 days to ensure at least one full daily candle is returned.
    """
    logger.debug(f"Executing {__name__}.get_latest_ohlcv for slug: {slug}...")

    to_date = datetime.now(timezone.utc)
    from_date = to_date - timedelta(days=2)
    from_date_str = from_date.isoformat().replace('+00:00', 'Z')
    to_date_str = to_date.isoformat().replace('+00:00', 'Z')

    # This can reuse the new high-priority function
    return fetch_ohlcv(slug, from_date_str, to_date_str)
