import os
import san
import logging
from datetime import datetime, timedelta, timezone
from san.error import SanError
from typing import List, Dict, Any, Optional
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

def _get_api_key() -> Optional[str]:
    """Checks for and returns the Santiment API key."""
    api_key = os.getenv("SANTIMENT_API_KEY")
    if not api_key:
        logger.warning("SANTIMENT_API_KEY not found. Fetching data from Santiment will fail.")
    return api_key

@retry_with_backoff(retries=3)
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

@retry_with_backoff(retries=3)
def get_all_metrics(slug: str) -> Dict[str, List[Dict[str, Any]]]:
    """
    Fetches all non-derivatives metrics for a given asset from Santiment
    using a single, optimized GraphQL request with aliases to reduce network latency.
    Includes OHLCV, Sentiment, Exchange Flows, and Whale Transactions (100k & 1M).
    """
    logger.debug(f"Executing optimized {__name__}.get_all_metrics for slug: {slug}...")

    if not _get_api_key():
        return {}

    to_date = datetime.now(timezone.utc)
    to_date_str = to_date.isoformat().replace('+00:00', 'Z')

    # Bolt: Aumentamos el historial de OHLCV a 250 días para permitir el cálculo de SMA_200.
    # Esto sigue estando dentro del límite de 1 año del tier gratuito de Santiment.
    from_date_ohlcv_str = (to_date - timedelta(days=250)).isoformat().replace('+00:00', 'Z')

    # Métricas restringidas (lag de 30 días para tier gratuito)
    from_date_30d_str = (to_date - timedelta(days=30)).isoformat().replace('+00:00', 'Z')
    from_date_32d_str = (to_date - timedelta(days=32)).isoformat().replace('+00:00', 'Z')
    from_date_31d_str = (to_date - timedelta(days=31)).isoformat().replace('+00:00', 'Z')

    # Bolt Optimization: Un solo request con alias en lugar de multiple requests secuenciales.
    query = f"""
    {{
      ohlcv: ohlc(
          slug: "{slug}",
          from: "{from_date_ohlcv_str}",
          to: "{to_date_str}",
          interval: "1d"
      ) {{
        datetime
        openPriceUsd
        highPriceUsd
        lowPriceUsd
        closePriceUsd
      }}
      sentiment: getMetric(metric: "sentiment_balance_total") {{
        timeseriesData(slug: "{slug}", from: "{from_date_32d_str}", to: "{from_date_31d_str}", interval: "1d") {{
          datetime
          value
        }}
      }}
      inflow: getMetric(metric: "exchange_inflow") {{
        timeseriesData(slug: "{slug}", from: "{from_date_30d_str}", to: "{to_date_str}", interval: "1d") {{
          datetime
          value
        }}
      }}
      outflow: getMetric(metric: "exchange_outflow") {{
        timeseriesData(slug: "{slug}", from: "{from_date_30d_str}", to: "{to_date_str}", interval: "1d") {{
          datetime
          value
        }}
      }}
      whale_100k: getMetric(metric: "whale_transaction_count_100k_usd") {{
        timeseriesData(slug: "{slug}", from: "{from_date_30d_str}", to: "{to_date_str}", interval: "1d") {{
          datetime
          value
        }}
      }}
      whale_1m: getMetric(metric: "whale_transaction_count_1m_usd") {{
        timeseriesData(slug: "{slug}", from: "{from_date_30d_str}", to: "{to_date_str}", interval: "1d") {{
          datetime
          value
        }}
      }}
    }}
    """

    logger.info(f"⚡ Bolt: Fetching combined metrics (OHLCV, Sentiment, Flows, Whales) for {slug}...")
    response = san.graphql.execute_gql(query)

    ohlcv_raw = response.get('ohlcv', [])
    if not ohlcv_raw:
        logger.critical(f"CRITICAL: OHLCV data for {slug} is empty or null from combined API call.")
        return {}

    ohlcv_data = [
        {
            'datetime': item['datetime'],
            'open': item.get('openPriceUsd'),
            'high': item.get('highPriceUsd'),
            'low': item.get('lowPriceUsd'),
            'close': item.get('closePriceUsd')
        }
        for item in ohlcv_raw if item is not None
    ]

    parsed_data = {
        "ohlcv": ohlcv_data,
        "sentiment_balance": response.get('sentiment', {}).get('timeseriesData', []) if response.get('sentiment') else [],
        "exchange_inflow": response.get('inflow', {}).get('timeseriesData', []) if response.get('inflow') else [],
        "exchange_outflow": response.get('outflow', {}).get('timeseriesData', []) if response.get('outflow') else [],
        "whale_100k": response.get('whale_100k', {}).get('timeseriesData', []) if response.get('whale_100k') else [],
        "whale_1m": response.get('whale_1m', {}).get('timeseriesData', []) if response.get('whale_1m') else [],
    }

    logger.info(f"Successfully fetched all metrics for {slug}.")
    logger.debug(f"{__name__}.get_all_metrics completed.")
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
