import pandas as pd
import requests

KRAKEN_API_URL = "https://api.kraken.com/0/public/OHLC"

def get_ohlc_data(pair: str, interval: int = 1440) -> pd.DataFrame:
    """
    Fetches historical OHLC data from Kraken's public API and returns it as a pandas DataFrame.

    :param pair: The asset pair to fetch data for (e.g., 'XBTUSD').
    :param interval: The time frame interval in minutes. Default is 1440 (1 day).
    :return: A pandas DataFrame with the OHLC data.
    """
    params = {
        'pair': pair,
        'interval': interval
    }

    try:
        response = requests.get(KRAKEN_API_URL, params=params)
        response.raise_for_status()  # Raise an exception for bad status codes
        data = response.json()

        if data.get('error'):
            raise ValueError(f"Kraken API returned an error: {data['error']}")

        # The actual OHLC data is nested under the pair name in the 'result' dict
        ohlc_list = data.get('result', {}).get(pair)
        if not ohlc_list:
            raise ValueError(f"No OHLC data found for pair '{pair}' in Kraken API response.")

        # Define the column names based on Kraken's response structure
        columns = ['Open_time', 'Open', 'High', 'Low', 'Close', 'vwap', 'volume', 'count']

        df = pd.DataFrame(ohlc_list, columns=columns)

        # We only need the core OHLC data
        df = df[['Open_time', 'Open', 'High', 'Low', 'Close']]

        # Convert timestamp (seconds) to datetime objects and set as index
        df['Open_time'] = pd.to_datetime(df['Open_time'], unit='s')
        df.set_index('Open_time', inplace=True)

        # Convert numeric columns to appropriate types
        numeric_cols = ['Open', 'High', 'Low', 'Close']
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        return df

    except requests.exceptions.RequestException as e:
        print(f"An error occurred while fetching data from Kraken: {e}")
        # Return an empty DataFrame or raise an exception, depending on desired error handling
        return pd.DataFrame()
    except (ValueError, KeyError) as e:
        print(f"An error occurred while parsing data from Kraken: {e}")
        return pd.DataFrame()
