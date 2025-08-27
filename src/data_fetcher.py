import os
import san
import logging
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

def get_all_metrics(slug: str) -> dict:
    """
    Fetches all required metrics for a given asset from the Santiment API
    using a single, unified GraphQL query.
    """
    logger.debug(f"Executing {__name__}.get_all_metrics for slug: {slug}...")
    if not os.getenv("SANTIMENT_API_KEY"):
        logger.warning("SANTIMENT_API_KEY not found. Fetching data from Santiment will fail.")
        logger.debug(f"{__name__}.get_all_metrics completed early: no API key.")
        return {}

    to_date = datetime.now(timezone.utc)
    from_date_60d = to_date - timedelta(days=60)
    from_date_30d = to_date - timedelta(days=30)
    from_date_2d = to_date - timedelta(days=2)

    to_date_str = to_date.isoformat().replace('+00:00', 'Z')
    from_date_60d_str = from_date_60d.isoformat().replace('+00:00', 'Z')
    from_date_30d_str = from_date_30d.isoformat().replace('+00:00', 'Z')
    from_date_2d_str = from_date_2d.isoformat().replace('+00:00', 'Z')

    query = f"""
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
      getMetric(metric: "open_interest_aggregated") {{
        timeseriesData(
          slug: "{slug}",
          from: "{from_date_2d_str}",
          to: "{to_date_str}",
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
      getMetric(metric: "funding_rates_aggregated_by_exchange") {{
        timeseriesData(
          slug: "{slug}",
          from: "{from_date_2d_str}",
          to: "{to_date_str}",
          interval: "8h"
        ) {{
          datetime
          value
        }}
      }}
      getMetric(metric: "social_volume_total") {{
        timeseriesData(
          slug: "{slug}",
          from: "{from_date_2d_str}",
          to: "{to_date_str}",
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
      getMetric(metric: "sentiment_balance_total") {{
        timeseriesData(
          slug: "{slug}",
          from: "{from_date_2d_str}",
          to: "{to_date_str}",
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
      getMetric(metric: "exchange_inflow") {{
        timeseriesData(
          slug: "{slug}",
          from: "{from_date_30d_str}",
          to: "{to_date_str}",
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
      getMetric(metric: "exchange_outflow") {{
        timeseriesData(
          slug: "{slug}",
          from: "{from_date_30d_str}",
          to: "{to_date_str}",
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
    }}
    """

    try:
        logger.info(f"Fetching unified metrics from Santiment for {slug}...")
        response = san.graphql.execute_gql(query, timeout=30) # Increased timeout for large queries
        logger.info("Successfully fetched data from Santiment.")

        ohlc_data = response.get('ohlc', [])
        parsed_ohlcv = [
            {
                'datetime': item['datetime'],
                'open': item.get('openPriceUsd'),
                'high': item.get('highPriceUsd'),
                'low': item.get('lowPriceUsd'),
                'close': item.get('closePriceUsd')
            }
            for item in ohlc_data
        ]

        parsed_data = {
            "ohlcv": parsed_ohlcv,
            "open_interest": response.get('getMetric_0', {}).get('timeseriesData', []),
            "funding_rate": response.get('getMetric_1', {}).get('timeseriesData', []),
            "social_volume": response.get('getMetric_2', {}).get('timeseriesData', []),
            "sentiment_balance": response.get('getMetric_3', {}).get('timeseriesData', []),
            "exchange_inflow": response.get('getMetric_4', {}).get('timeseriesData', []),
            "exchange_outflow": response.get('getMetric_5', {}).get('timeseriesData', []),
        }
        logger.debug(f"{__name__}.get_all_metrics completed successfully.")
        return parsed_data

    except Exception as e:
        logger.error(f"Fallo en {__name__} al obtener datos de Santiment: {e}", exc_info=True)
        logger.debug(f"{__name__}.get_all_metrics completed with error.")
        return {}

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
        response = san.graphql.execute_gql(query, timeout=15)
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
            for item in ohlc_data
        ]
        logger.debug(f"{__name__}.get_latest_ohlcv completed successfully.")
        return parsed_ohlcv
    except Exception as e:
        logger.error(f"Fallo en {__name__} al obtener últimos datos OHLCV: {e}", exc_info=True)
        return []
