import os
import san
import logging
from datetime import datetime, timedelta, timezone
from san.error import SanError

logger = logging.getLogger(__name__)

def _fetch_metric(slug, metric, from_date_str, to_date_str, interval="1d"):
    """
    Fetches a single metric from Santiment, handling errors gracefully.
    """
    query = f"""
    {{
      getMetric(metric: "{metric}") {{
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
        logger.info(f"Fetching Santiment metric: {metric} for {slug}...")
        response = san.graphql.execute_gql(query)
        logger.info(f"Successfully fetched {metric}.")
        return response.get('getMetric', {}).get('timeseriesData', [])
    except SanError as e:
        logger.warning(f"Could not fetch Santiment metric '{metric}' for {slug}. Reason: {e}. Proceeding without it.")
        return []
    except Exception as e:
        logger.error(f"An unexpected error occurred while fetching metric '{metric}': {e}", exc_info=True)
        return []

def get_all_metrics(slug: str) -> dict:
    """
    Fetches all non-derivatives metrics for a given asset from the Santiment API
    using multiple, isolated queries for resilience.
    Derivatives data is fetched from Coinglass.
    """
    logger.debug(f"Executing resilient {__name__}.get_all_metrics for slug: {slug}...")
    if not os.getenv("SANTIMENT_API_KEY"):
        logger.warning("SANTIMENT_API_KEY not found. Fetching data from Santiment will fail.")
        return {}

    to_date = datetime.now(timezone.utc)
    from_date_60d_str = (to_date - timedelta(days=60)).isoformat().replace('+00:00', 'Z')
    from_date_30d_str = (to_date - timedelta(days=30)).isoformat().replace('+00:00', 'Z')
    from_date_2d_str = (to_date - timedelta(days=2)).isoformat().replace('+00:00', 'Z')
    to_date_str = to_date.isoformat().replace('+00:00', 'Z')

    # 1. Fetch critical OHLCV data first.
    ohlcv_query = f"""
    {{
      ohlc(
          slug: "{slug}",
          from: "{from_date_60d_str}",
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
        response = san.graphql.execute_gql(ohlcv_query)
        logger.info("Successfully fetched OHLCV data.")
        ohlc_data = response.get('ohlc', [])
        if not ohlc_data:
            logger.critical(f"OHLCV data for {slug} is empty or null. Cannot proceed.")
            return {}
    except SanError as e:
        logger.critical(f"Could not fetch CRITICAL metric OHLCV for {slug}. Aborting cycle. Reason: {e}", exc_info=True)
        return {}

    parsed_ohlcv = [
        {
            'datetime': item['datetime'],
            'open': item.get('openPriceUsd'),
            'high': item.get('highPriceUsd'),
            'low': item.get('lowPriceUsd'),
            'close': item.get('closePriceUsd')
        }
        for item in ohlc_data if item is not None
    ]

    # 2. Fetch secondary metrics with graceful degradation.
    parsed_data = {
        "ohlcv": parsed_ohlcv,
        "social_volume": _fetch_metric(slug, "social_volume_total", from_date_2d_str, to_date_str),
        "sentiment_balance": _fetch_metric(slug, "sentiment_balance_total", from_date_2d_str, to_date_str),
        "exchange_inflow": _fetch_metric(slug, "exchange_inflow", from_date_30d_str, to_date_str),
        "exchange_outflow": _fetch_metric(slug, "exchange_outflow", from_date_30d_str, to_date_str),
    }

    logger.debug(f"{__name__}.get_all_metrics completed successfully.")
    return parsed_data

def get_latest_ohlcv(slug: str) -> list:
    """
    Fetches the latest OHLCV data for a given asset from the Santiment API.
    It queries the last 2 days to ensure at least one full daily candle is returned.
    """
    logger.debug(f"Executing {__name__}.get_latest_ohlcv for slug: {slug}...")
    if not os.getenv("SANTIMENT_API_KEY"):
        logger.warning("SANTIMENT_API_KEY not found. Fetching data will fail.")
        return []

    to_date = datetime.now(timezone.utc)
    from_date = to_date - timedelta(days=2)
    to_date_str = to_date.isoformat().replace('+00:00', 'Z')
    from_date_str = from_date.isoformat().replace('+00:00', 'Z')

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
        logger.info(f"Fetching latest OHLCV from Santiment for {slug}...")
        response = san.graphql.execute_gql(query)
        logger.info("Successfully fetched latest OHLCV data.")

        ohlc_data = response.get('ohlc', [])
        parsed_ohlcv = [
            {
                'datetime': item['datetime'],
                'open': item.get('openPriceUsd'),
                'high': item.get('highPriceUsd'),
                'low': item.get('lowPriceUsd'),
                'close': item.get('closePriceUsd')
            }
            for item in ohlc_data if item is not None
        ]
        logger.debug(f"{__name__}.get_latest_ohlcv completed successfully.")
        return parsed_ohlcv
    except Exception as e:
        logger.error(f"Fallo en {__name__} al obtener últimos datos OHLCV: {e}", exc_info=True)
        return []
