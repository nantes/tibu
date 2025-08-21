import requests

KRAKEN_API_URL = "https://api.kraken.com/0/public/Ticker"

def get_derivatives_data(pair: str) -> dict:
    """
    Fetches ticker data from Kraken to be used as a proxy for derivatives analysis.
    Specifically, it extracts volume and price data.

    :param pair: The asset pair to fetch data for (e.g., 'XBTUSD').
    :return: A dictionary containing the raw data needed for analysis.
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
        ticker_info = result[actual_pair_key]

        return {
            'price_data': ticker_info.get('p'),
            'open_price': ticker_info.get('o'),
            'volume_data': ticker_info.get('v')
        }

    except requests.exceptions.RequestException as e:
        print(f"An error occurred while fetching derivatives proxy data from Kraken: {e}")
        return {}
    except (ValueError, KeyError, StopIteration) as e:
        print(f"An error occurred while parsing derivatives proxy data from Kraken: {e}")
        return {}
