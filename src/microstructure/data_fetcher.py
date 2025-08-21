import requests

KRAKEN_ORDER_BOOK_URL = "https://api.kraken.com/0/public/Depth"

def get_order_book_data(pair: str, count: int = 100) -> dict:
    """
    Fetches Level 2 order book data (bids and asks) from Kraken.

    :param pair: The asset pair to fetch data for (e.g., 'XBTUSD').
    :param count: The number of bid/ask levels to retrieve.
    :return: A dictionary containing the 'bids' and 'asks' lists.
             Returns an empty dictionary if an error occurs.
    """
    params = {'pair': pair, 'count': count}

    try:
        response = requests.get(KRAKEN_ORDER_BOOK_URL, params=params)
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
        print(f"An error occurred while fetching order book data from Kraken: {e}")
        return {}
    except (ValueError, KeyError, StopIteration) as e:
        print(f"An error occurred while parsing order book data from Kraken: {e}")
        return {}
