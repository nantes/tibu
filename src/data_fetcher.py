import os
import san
from datetime import datetime, timedelta

def get_all_metrics(slug: str) -> dict:
    """
    Fetches all required metrics for a given asset from the Santiment API
    using a single, unified GraphQL query.
    """
    # Set the Santiment API key from environment variables
    # The sanpy library automatically picks it up if it's set
    if not os.getenv("SANTIMENT_API_KEY"):
        print("Warning: SANTIMENT_API_KEY not found. Fetching data will fail.")
        return {}

    # Define time range for the query (last 60 days for TA)
    to_date = datetime.now()
    from_date = to_date - timedelta(days=60)

    # This is a large, multi-part GraphQL query constructed as a string.
    # It fetches all the data we need in a single API call.
    query = f"""
    {{
      getMetric(metric: "price_ohlcv") {{
        timeseriesData(
          slug: "{slug}",
          from: "{from_date.isoformat()}",
          to: "{to_date.isoformat()}",
          interval: "1d"
        ) {{
          datetime
          valueOhlc {{ open high low close volume }}
        }}
      }}
      getMetric(metric: "open_interest_aggregated") {{
        timeseriesData(
          slug: "{slug}",
          from: "{(to_date - timedelta(days=2)).isoformat()}",
          to: "{to_date.isoformat()}",
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
      getMetric(metric: "funding_rates_aggregated_by_exchange") {{
        timeseriesData(
          slug: "{slug}",
          from: "{(to_date - timedelta(days=2)).isoformat()}",
          to: "{to_date.isoformat()}",
          interval: "8h"
        ) {{
          datetime
          value
        }}
      }}
      getMetric(metric: "social_volume_total") {{
        timeseriesData(
          slug: "{slug}",
          from: "{(to_date - timedelta(days=2)).isoformat()}",
          to: "{to_date.isoformat()}",
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
      getMetric(metric: "sentiment_balance_total") {{
        timeseriesData(
          slug: "{slug}",
          from: "{(to_date - timedelta(days=2)).isoformat()}",
          to: "{to_date.isoformat()}",
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
      getMetric(metric: "exchange_inflow") {{
        timeseriesData(
          slug: "{slug}",
          from: "{(to_date - timedelta(days=30)).isoformat()}",
          to: "{to_date.isoformat()}",
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
      getMetric(metric: "exchange_outflow") {{
        timeseriesData(
          slug: "{slug}",
          from: "{(to_date - timedelta(days=30)).isoformat()}",
          to: "{to_date.isoformat()}",
          interval: "1d"
        ) {{
          datetime
          value
        }}
      }}
    }}
    """

    try:
        # Execute the query
        response = san.graphql.execute_gql(query)

        # The response is a nested dictionary. We parse it into a flat structure.
        # sanpy aliases metrics to getMetric_0, getMetric_1, etc.

        # Handle the nested 'valueOhlc' field for the ohlcv metric
        ohlcv_data = response.get('getMetric_0', {}).get('timeseriesData', [])
        parsed_ohlcv = [
            {'datetime': item['datetime'], **item['valueOhlc']}
            for item in ohlcv_data if 'valueOhlc' in item and item['valueOhlc']
        ]

        parsed_data = {
            "ohlcv": parsed_ohlcv,
            "open_interest": response.get('getMetric_1', {}).get('timeseriesData', []),
            "funding_rate": response.get('getMetric_2', {}).get('timeseriesData', []),
            "social_volume": response.get('getMetric_3', {}).get('timeseriesData', []),
            "sentiment_balance": response.get('getMetric_4', {}).get('timeseriesData', []),
            "exchange_inflow": response.get('getMetric_5', {}).get('timeseriesData', []),
            "exchange_outflow": response.get('getMetric_6', {}).get('timeseriesData', []),
        }
        return parsed_data

    except Exception as e:
        print(f"An error occurred fetching data from Santiment: {e}")
        return {}
