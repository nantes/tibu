import requests

KRAKEN_API_URL = "https://api.kraken.com/0/public/Ticker"

def get_ticker_data(pair: str) -> dict:
    """
    Fetches ticker data from Kraken for microstructure analysis.

    :param pair: The asset pair to fetch data for (e.g., 'XBTUSD').
    :return: A dictionary containing the ticker information for the specified pair.
             Returns an empty dictionary if an error occurs.
    """
    params = {'pair': pair}

    try:
        response = requests.get(KRAKEN_API_URL, params=params)
        response.raise_for_status()
        data = response.json()

        if data.get('error'):
            raise ValueError(f"Kraken API returned an error: {data['error']}")

        result = data.get('result')
        if not result:
            raise ValueError("Kraken API response is missing 'result' field.")

        # The key for the pair data in the result can be different from the input pair
        # e.g., input 'XBTUSD', key might be 'XXBTZUSD'. We get the first key.
        actual_pair_key = next(iter(result))
        return result[actual_pair_key]

    except requests.exceptions.RequestException as e:
        print(f"An error occurred while fetching microstructure data from Kraken: {e}")
        return {}
    except (ValueError, KeyError, StopIteration) as e:
        print(f"An error occurred while parsing microstructure data from Kraken: {e}")
        return {}
