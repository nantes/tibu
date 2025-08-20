from binance.client import Client

def get_order_book_snapshot(symbol: str) -> dict:
    """
    Fetches a snapshot of the current order book for a given symbol.

    :param symbol: The futures symbol (e.g., 'BTCUSDT').
    :return: A dictionary representing the order book (with 'bids' and 'asks').
             Returns an empty dict on error.
    """
    try:
        client = Client("", "")
        # The get_order_book function limit defaults to 100, max is 5000.
        # 100 is sufficient for a basic snapshot.
        order_book = client.get_order_book(symbol=symbol, limit=100)
        return order_book

    except Exception as e:
        print(f"An error occurred while fetching order book data: {e}")
        return {}
