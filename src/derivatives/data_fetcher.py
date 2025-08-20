import pandas as pd
from binance.client import Client

def get_derivatives_data(symbol: str, limit: int = 100, client=None) -> dict:
    """
    Fetches open interest and funding rate data for a given symbol from Binance Futures.

    :param symbol: The futures symbol (e.g., 'BTCUSDT').
    :param limit: The number of data points to retrieve for funding rates.
    :param client: An optional API client instance for testing.
    :return: A dictionary containing two pandas DataFrames: 'open_interest' and 'funding_rate'.
             Returns an empty dict on error.
    """
    if not client:
        # This function now requires a client to be injected for proper operation.
        # In production, the real client will be passed from main.
        # In testing, a mock client will be passed.
        # This fallback is for safety but shouldn't be relied upon.
        try:
            client = Client("", "")
        except Exception as e:
            print(f"An error occurred while creating Binance client: {e}")
            return {}

    results = {}
    try:
        # --- Fetch Open Interest History ---
        # Note: Binance API for open interest history requires a 'period'
        # (e.g., '5m', '1h'). We'll use 1h for this example.
        oi_data = client.get_open_interest_hist(symbol=symbol, period='1h', limit=limit)
        if oi_data:
            oi_df = pd.DataFrame(oi_data)
            oi_df['timestamp'] = pd.to_datetime(oi_df['timestamp'], unit='ms')
            oi_df.set_index('timestamp', inplace=True)
            # Convert columns to numeric
            numeric_cols = ['sumOpenInterest', 'sumOpenInterestValue']
            for col in numeric_cols:
                oi_df[col] = pd.to_numeric(oi_df[col], errors='coerce')
            results['open_interest'] = oi_df

        # --- Fetch Funding Rate History ---
        fr_data = client.funding_rate_history(symbol=symbol, limit=limit)
        if fr_data:
            fr_df = pd.DataFrame(fr_data)
            fr_df['fundingTime'] = pd.to_datetime(fr_df['fundingTime'], unit='ms')
            fr_df.set_index('fundingTime', inplace=True)
            fr_df['fundingRate'] = pd.to_numeric(fr_df['fundingRate'], errors='coerce')
            results['funding_rate'] = fr_df[['fundingRate']]

        return results

    except Exception as e:
        print(f"An error occurred while fetching derivatives data: {e}")
        # Geo-restriction errors from Binance often appear this way.
        return {}
