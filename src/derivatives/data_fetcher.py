import pandas as pd
from pycoingecko import CoinGeckoAPI

def get_market_data(coin_id: str, vs_currency: str, client=None) -> list:
    """
    Fetches general market data for a given coin from CoinGecko.
    This replaces the previous derivatives data fetcher.

    :param coin_id: The coin ID to fetch data for (e.g., 'bitcoin').
    :param vs_currency: The currency to compare against (e.g., 'usd').
    :param client: An optional API client instance for testing.
    :return: A list of dictionaries containing market data.
    """
    if client is None:
        client = CoinGeckoAPI()

    try:
        # The /coins/markets endpoint provides a rich set of data
        market_data = client.get_coins_markets(
            vs_currency=vs_currency,
            ids=coin_id
        )
        return market_data
    except Exception as e:
        print(f"An error occurred while fetching CoinGecko market data: {e}")
        return []
