import os
import san
import logging
import math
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

def _parse_ohlcv(ohlc_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Helper to parse OHLCV data from Santiment format to internal format."""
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

@retry_with_backoff(retries=3)
def _execute_gql_with_retry(query: str) -> Dict[str, Any]:
    """Executes GraphQL query with retry logic."""
    return san.graphql.execute_gql(query)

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
    return _parse_ohlcv(ohlc_data)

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

def get_batch_metrics(slugs: List[str]) -> Dict[str, Dict[str, List[Dict[str, Any]]]]:
    """
    Fetches metrics for multiple assets in batches to optimize network usage.
    Returns a dictionary keyed by slug, containing the metrics for each asset.
    """
    if not slugs:
        return {}

    if not _get_api_key():
        return {}

    logger.debug(f"Executing {__name__}.get_batch_metrics for {len(slugs)} slugs...")

    to_date = datetime.now(timezone.utc)
    to_date_str = to_date.isoformat().replace('+00:00', 'Z')
    from_date_ohlcv_str = (to_date - timedelta(days=250)).isoformat().replace('+00:00', 'Z')
    from_date_30d_str = (to_date - timedelta(days=30)).isoformat().replace('+00:00', 'Z')
    from_date_32d_str = (to_date - timedelta(days=32)).isoformat().replace('+00:00', 'Z')
    from_date_31d_str = (to_date - timedelta(days=31)).isoformat().replace('+00:00', 'Z')

    BATCH_SIZE = 5
    results = {}

    num_batches = math.ceil(len(slugs) / BATCH_SIZE)

    for batch_idx in range(num_batches):
        batch_slugs = slugs[batch_idx * BATCH_SIZE : (batch_idx + 1) * BATCH_SIZE]
        logger.info(f"⚡ Bolt: Fetching batch {batch_idx + 1}/{num_batches} for slugs: {batch_slugs}")

        query_parts = []
        for i, slug in enumerate(batch_slugs):
            # We use index-based aliases to avoid issues with special characters in slugs
            query_parts.append(f"""
              ohlcv_{i}: ohlc(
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
              sentiment_{i}: getMetric(metric: "sentiment_balance_total") {{
                timeseriesData(slug: "{slug}", from: "{from_date_32d_str}", to: "{from_date_31d_str}", interval: "1d") {{
                  datetime
                  value
                }}
              }}
              inflow_{i}: getMetric(metric: "exchange_inflow") {{
                timeseriesData(slug: "{slug}", from: "{from_date_30d_str}", to: "{to_date_str}", interval: "1d") {{
                  datetime
                  value
                }}
              }}
              outflow_{i}: getMetric(metric: "exchange_outflow") {{
                timeseriesData(slug: "{slug}", from: "{from_date_30d_str}", to: "{to_date_str}", interval: "1d") {{
                  datetime
                  value
                }}
              }}
              whale_100k_{i}: getMetric(metric: "whale_transaction_count_100k_usd_to_inf") {{
                timeseriesData(slug: "{slug}", from: "{from_date_30d_str}", to: "{to_date_str}", interval: "1d") {{
                  datetime
                  value
                }}
              }}
              whale_1m_{i}: getMetric(metric: "whale_transaction_count_1m_usd_to_inf") {{
                timeseriesData(slug: "{slug}", from: "{from_date_30d_str}", to: "{to_date_str}", interval: "1d") {{
                  datetime
                  value
                }}
              }}
            """)

        full_query = "{\n" + "\n".join(query_parts) + "\n}"

        try:
            # Execute with retry logic
            response = _execute_gql_with_retry(full_query)

            for i, slug in enumerate(batch_slugs):
                ohlcv_raw = response.get(f'ohlcv_{i}', [])

                # Check critical data existence
                if not ohlcv_raw:
                     logger.error(f"CRITICAL: OHLCV data for {slug} is empty in batch fetch.")
                     # We skip adding this slug to results, effectively treating it as failed
                     continue

                parsed_data = {
                    "ohlcv": _parse_ohlcv(ohlcv_raw),
                    "sentiment_balance": response.get(f'sentiment_{i}', {}).get('timeseriesData', []) if response.get(f'sentiment_{i}') else [],
                    "exchange_inflow": response.get(f'inflow_{i}', {}).get('timeseriesData', []) if response.get(f'inflow_{i}') else [],
                    "exchange_outflow": response.get(f'outflow_{i}', {}).get('timeseriesData', []) if response.get(f'outflow_{i}') else [],
                    "whale_100k": response.get(f'whale_100k_{i}', {}).get('timeseriesData', []) if response.get(f'whale_100k_{i}') else [],
                    "whale_1m": response.get(f'whale_1m_{i}', {}).get('timeseriesData', []) if response.get(f'whale_1m_{i}') else [],
                }
                results[slug] = parsed_data

        except Exception as e:
            logger.error(f"Error fetching batch {batch_idx + 1}: {e}")
            # If a batch fails entirely after retries, those slugs will be missing from results.

    return results

def get_all_metrics(slug: str) -> Dict[str, List[Dict[str, Any]]]:
    """
    Fetches all non-derivatives metrics for a given asset from Santiment.
    Wrapper around get_batch_metrics for single asset backward compatibility.
    """
    batch_result = get_batch_metrics([slug])
    return batch_result.get(slug, {})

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

    return fetch_ohlcv(slug, from_date_str, to_date_str)

def get_sentiment_score(**kwargs) -> Optional[Dict[str, Any]]:
    """
    Adapter for SentimentAnalyzer compliance.
    Fetches sentiment balance and normalizes it to a score.
    """
    slug = kwargs.get('asset_slug') or kwargs.get('asset_name')
    if not slug:
        logger.warning("Santiment adapter called without asset_slug.")
        return None

    to_date = datetime.now(timezone.utc)
    from_date = to_date - timedelta(days=2) # Fetch last 2 days to get latest
    from_date_str = from_date.isoformat().replace('+00:00', 'Z')
    to_date_str = to_date.isoformat().replace('+00:00', 'Z')

    data = fetch_sentiment_balance(slug, from_date_str, to_date_str)
    
    if not data:
        return None

    # Get latest value
    latest_val = data[-1]['value']
    
    # Normalize (Basic heuristic: Sigmoid-ish or simply claming)
    # Sentiment balance can be very large positive or negative numbers.
    # We treat > 0 as positive, < 0 as negative.
    # For a score between -1 and 1, we can use tanh or simple clamping.
    # Let's assume range can be +/- 1000 for large assets? 
    # Actually, let's just return the raw value normalized roughly.
    import math
    score = math.tanh(latest_val / 1000.0) # Soft clamp around 1000

    return {
        'score': score,
        'headlines': [], # Santiment sentiment balance doesn't give specific headlines here
        'raw_value': latest_val
    }
