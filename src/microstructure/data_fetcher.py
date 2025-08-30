import requests
import logging
from typing import List, Tuple, Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_order_book_depth(pair: str = 'BTC/USD') -> Dict[str, List[List[float]]]:
    """
    Fetches the order book depth for a given currency pair from Kraken.

    Args:
        pair: The currency pair to fetch (e.g., 'BTC/USD').
              The format should be adaptable to Kraken's API format.

    Returns:
        A dictionary with 'bids' and 'asks' lists.
        Each list contains [price, volume] entries.
        Returns an empty dictionary if an error occurs.
    """
    # Kraken uses pair codes without slashes, e.g., XBTUSD for BTC/USD
    # We need to translate the common format to Kraken's format.
    # Normalize the input pair to handle variations like 'BTCUSDT' vs 'BTC/USD'
    normalized_pair = pair.upper().replace('USDT', '/USD')

    # Kraken uses specific tickers, e.g., XXBTZUSD for BTC/USD.
    pair_mapping = {
        'BTC/USD': 'XXBTZUSD',
        'ETH/USD': 'XETHZUSD'
    }
    kraken_pair = pair_mapping.get(normalized_pair)
    if not kraken_pair:
        logging.error(f"Pair '{pair}' (normalized to '{normalized_pair}') is not supported in the current mapping.")
        return {"bids": [], "asks": []}

    url = f"https://api.kraken.com/0/public/Depth?pair={kraken_pair}"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()  # Raise an exception for bad status codes

        data = response.json()

        # Check for Kraken API errors
        if data.get('error'):
            logging.error(f"Kraken API error: {data['error']}")
            return {"bids": [], "asks": []}

        # The actual data is nested under the pair name in the result
        result = data.get('result', {})
        if kraken_pair not in result:
            logging.error(f"Pair '{kraken_pair}' not found in Kraken API response.")
            return {"bids": [], "asks": []}

        order_book = result[kraken_pair]

        # Process bids and asks, converting strings to floats
        # Format: [<price>, <volume>, <timestamp>] -> we need [price, volume]
        bids = [[float(p), float(v)] for p, v, t in order_book.get('bids', [])]
        asks = [[float(p), float(v)] for p, v, t in order_book.get('asks', [])]

        logging.info(f"Successfully fetched order book for {pair}. Bids: {len(bids)}, Asks: {len(asks)}")

        return {"bids": bids, "asks": asks}

    except requests.exceptions.RequestException as e:
        logging.error(f"Error fetching order book data from Kraken: {e}")
        return {"bids": [], "asks": []}
    except ValueError as e:
        logging.error(f"Error parsing JSON response: {e}")
        return {"bids": [], "asks": []}

if __name__ == '__main__':
    # Example usage for testing
    logging.info("--- Testing BTC/USD ---")
    btc_order_book = get_order_book_depth('BTC/USD')
    if btc_order_book and btc_order_book['bids'] and btc_order_book['asks']:
        print(f"BTC/USD Bids (Top 5): {btc_order_book['bids'][:5]}")
        print(f"BTC/USD Asks (Top 5): {btc_order_book['asks'][:5]}")
    else:
        print("Failed to fetch BTC/USD order book.")

    print("\n" + "="*40 + "\n")

    logging.info("--- Testing ETH/USD ---")
    eth_order_book = get_order_book_depth('ETH/USD')
    if eth_order_book and eth_order_book['bids'] and eth_order_book['asks']:
        print(f"ETH/USD Bids (Top 5): {eth_order_book['bids'][:5]}")
        print(f"ETH/USD Asks (Top 5): {eth_order_book['asks'][:5]}")
    else:
        print("Failed to fetch ETH/USD order book.")

    print("\n" + "="*40 + "\n")

    logging.info("--- Testing unsupported pair ---")
    invalid_order_book = get_order_book_depth('XRP/USD')
    if not invalid_order_book['bids'] and not invalid_order_book['asks']:
        print("Correctly handled unsupported pair.")
    else:
        print("Failed to handle unsupported pair.")
