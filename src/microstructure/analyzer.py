import numpy as np

def analyze_spread(ticker_data: dict) -> dict:
    """
    Analyzes the bid-ask spread from Kraken ticker data.

    :param ticker_data: The dictionary of ticker data from Kraken for a single pair.
    :return: A dictionary containing the spread percentage.
    """
    if not ticker_data:
        return {}

    try:
        # 'a' is the ask array [<price>, <whole lot volume>, <lot volume>]
        # 'b' is the bid array [<price>, <whole lot volume>, <lot volume>]
        ask_price = float(ticker_data.get('a', [None])[0])
        bid_price = float(ticker_data.get('b', [None])[0])

        if ask_price is None or bid_price is None or ask_price == 0:
            return {}

        spread = ask_price - bid_price
        spread_percent = (spread / ask_price) * 100

        return {'spread_percent': spread_percent}

    except (TypeError, IndexError, ValueError) as e:
        print(f"Could not calculate spread from ticker_data: {ticker_data}. Error: {e}")
        return {}


def get_microstructure_signal(metrics: dict) -> int:
    """
    Generates a signal based on the bid-ask spread percentage.
    A tight spread suggests high liquidity (bullish), a wide spread suggests low liquidity (bearish).

    :param metrics: A dictionary with 'spread_percent'.
    :return: 1 for BUY, -1 for SELL, 0 for NEUTRAL.
    """
    spread = metrics.get('spread_percent')

    if spread is None:
        return 0

    # If spread is very tight (< 0.1%), it's a sign of a healthy, liquid market
    if spread < 0.1:
        return 1 # BUY
    # If spread is very wide (> 1%), it's a sign of low liquidity and high risk
    elif spread > 1.0:
        return -1 # SELL

    return 0 # NEUTRAL
