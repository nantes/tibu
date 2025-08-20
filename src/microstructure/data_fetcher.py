from pycoingecko import CoinGeckoAPI

def get_ticker_data(coin_id: str, client=None) -> dict:
    """
    Fetches ticker data for a given coin from multiple exchanges via CoinGecko.
    This replaces the previous order book snapshot fetcher.

    :param coin_id: The coin ID to fetch data for (e.g., 'bitcoin').
    :param client: An optional API client instance for testing.
    :return: A dictionary containing the ticker data.
    """
    if client is None:
        client = CoinGeckoAPI()

    try:
        # The /tickers endpoint provides bid/ask info from multiple exchanges
        ticker_data = client.get_coin_ticker_by_id(
            id=coin_id,
            exchange_ids='binance,kraken,coinbase' # Focus on major exchanges
        )
        return ticker_data
    except Exception as e:
        print(f"An error occurred while fetching CoinGecko ticker data: {e}")
        return {}
