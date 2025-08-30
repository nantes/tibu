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

def fetch_social_volume(slug: str, from_date_str: str, to_date_str: str) -> List[Dict[str, Any]]:
    """Fetches social_volume_total. A failure will be logged as a WARNING."""
    if not _get_api_key(): return []
    query = f"""{{ getMetric(metric: "social_volume_total") {{ timeseriesData(slug: "{slug}", from: "{from_date_str}", to: "{to_date_str}", interval: "1d") {{ datetime value }} }} }}"""
    try:
        logger.info(f"Fetching metric: social_volume_total for {slug}...")
        response = san.graphql.execute_gql(query)
        data = response.get('getMetric', {}).get('timeseriesData', [])
        logger.info("Successfully fetched social_volume_total.")
        return data
    except Exception as e:
        logger.warning(f"WARNING: Could not fetch 'social_volume_total' for {slug}. Reason: {e}. Proceeding without it.")
        return []

def fetch_sentiment_balance(slug: str, from_date_str: str, to_date_str: str) -> List[Dict[str, Any]]:
    """Fetches sentiment_balance_total. A failure will be logged as a WARNING."""
    if not _get_api_key(): return []
    query = f"""{{ getMetric(metric: "sentiment_balance_total") {{ timeseriesData(slug: "{slug}", from: "{from_date_str}", to: "{to_date_str}", interval: "1d") {{ datetime value }} }} }}"""
    try:
        logger.info(f"Fetching metric: sentiment_balance_total for {slug}...")
        response = san.graphql.execute_gql(query)
        data = response.get('getMetric', {}).get('timeseriesData', [])
        logger.info("Successfully fetched sentiment_balance_total.")
        return data
    except Exception as e:
        logger.warning(f"WARNING: Could not fetch 'sentiment_balance_total' for {slug}. Reason: {e}. Proceeding without it.")
        return []

def fetch_exchange_inflow(slug: str, from_date_str: str, to_date_str: str) -> List[Dict[str, Any]]:
    """Fetches exchange_inflow. A failure will be logged as a WARNING."""
    if not _get_api_key(): return []
    query = f"""{{ getMetric(metric: "exchange_inflow") {{ timeseriesData(slug: "{slug}", from: "{from_date_str}", to: "{to_date_str}", interval: "1d") {{ datetime value }} }} }}"""
    try:
        logger.info(f"Fetching metric: exchange_inflow for {slug}...")
        response = san.graphql.execute_gql(query)
        data = response.get('getMetric', {}).get('timeseriesData', [])
        logger.info("Successfully fetched exchange_inflow.")
        return data
    except Exception as e:
        logger.warning(f"WARNING: Could not fetch 'exchange_inflow' for {slug}. Reason: {e}. Proceeding without it.")
        return []

def fetch_exchange_outflow(slug: str, from_date_str: str, to_date_str: str) -> List[Dict[str, Any]]:
    """Fetches exchange_outflow. A failure will be logged as a WARNING."""
    if not _get_api_key(): return []
    query = f"""{{ getMetric(metric: "exchange_outflow") {{ timeseriesData(slug: "{slug}", from: "{from_date_str}", to: "{to_date_str}", interval: "1d") {{ datetime value }} }} }}"""
    try:
        logger.info(f"Fetching metric: exchange_outflow for {slug}...")
        response = san.graphql.execute_gql(query)
        data = response.get('getMetric', {}).get('timeseriesData', [])
        logger.info("Successfully fetched exchange_outflow.")
        return data
    except Exception as e:
        logger.warning(f"WARNING: Could not fetch 'exchange_outflow' for {slug}. Reason: {e}. Proceeding without it.")
        return []

def get_all_metrics(slug: str) -> Dict[str, List[Dict[str, Any]]]:
    """
    Fetches all non-derivatives metrics for a given asset from Santiment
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
        "social_volume": fetch_social_volume(slug, from_date_2d_str, to_date_str),
        "sentiment_balance": fetch_sentiment_balance(slug, from_date_2d_str, to_date_str),
        "exchange_inflow": fetch_exchange_inflow(slug, from_date_30d_str, to_date_str),
        "exchange_outflow": fetch_exchange_outflow(slug, from_date_30d_str, to_date_str),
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
