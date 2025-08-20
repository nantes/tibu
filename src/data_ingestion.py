import pandas as pd
from pycoingecko import CoinGeckoAPI

def get_ohlc_data(coin_id: str, vs_currency: str, days: int, client=None):
    """
    Fetches historical OHLC data from CoinGecko and returns it as a pandas DataFrame.

    :param coin_id: The coin ID to fetch data for (e.g., 'bitcoin').
    :param vs_currency: The currency to compare against (e.g., 'usd').
    :param days: The number of days to fetch data for.
    :param client: An optional API client instance for testing.
    :return: A pandas DataFrame with the OHLC data.
    """
    if client is None:
        client = CoinGeckoAPI()

    # Fetch the ohlc data
    ohlc_data = client.get_coin_ohlc_by_id(id=coin_id, vs_currency=vs_currency, days=days)

    if not ohlc_data:
        raise ValueError("No data returned from CoinGecko API.")

    # Define the column names
    columns = ['Open_time', 'Open', 'High', 'Low', 'Close']

    # Convert to DataFrame
    df = pd.DataFrame(ohlc_data, columns=columns)

    # Convert timestamp column to datetime objects
    df['Open_time'] = pd.to_datetime(df['Open_time'], unit='ms')

    # Convert numeric columns to appropriate types
    numeric_cols = ['Open', 'High', 'Low', 'Close']
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    # Set Open_time as the index
    df.set_index('Open_time', inplace=True)

    return df
