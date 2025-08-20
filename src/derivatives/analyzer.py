import pandas as pd

def analyze_market_data(market_data: list) -> dict:
    """
    Performs a basic analysis on general market data from CoinGecko.
    Extracts key metrics like volume and market cap change.

    :param market_data: The list of market data dicts from get_market_data.
    :return: A dictionary with calculated metrics.
    """
    if not market_data or not isinstance(market_data, list) or not market_data[0]:
        return {}

    # We only get data for one coin, so we look at the first element
    data = market_data[0]

    return {
        'price_change_24h_percent': data.get('price_change_percentage_24h', 0),
        'total_volume': data.get('total_volume', 0)
    }

def get_market_data_signal(metrics: dict) -> int:
    """
    Generates a trading signal based on market data metrics.
    A significant positive 24h price change is a BUY signal.

    :param metrics: A dictionary with calculated metrics.
    :return: 1 for BUY, -1 for SELL, 0 for NEUTRAL.
    """
    price_change = metrics.get('price_change_24h_percent')

    if price_change is None:
        return 0

    # If price change in the last 24h is > 5%, consider it a strong bullish signal
    if price_change > 5.0:
        return 1 # BUY
    # If price change in the last 24h is < -5%, consider it a strong bearish signal
    elif price_change < -5.0:
        return -1 # SELL

    return 0 # NEUTRAL
