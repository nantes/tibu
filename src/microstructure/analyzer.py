import numpy as np

def analyze_spread(ticker_data: dict) -> dict:
    """
    Analyzes the average bid-ask spread from ticker data.

    :param ticker_data: The dictionary of ticker data from get_ticker_data.
    :return: A dictionary containing the average spread percentage.
    """
    if not ticker_data or not ticker_data.get('tickers'):
        return {}

    spreads = []
    for ticker in ticker_data['tickers']:
        # The 'spread_percentage' key is provided by the CoinGecko API
        spread = ticker.get('spread_percentage')
        if spread is not None:
            spreads.append(spread)

    if not spreads:
        return {}

    return {'avg_spread_percent': np.mean(spreads)}


def get_microstructure_signal(metrics: dict) -> int:
    """
    Generates a signal based on the average bid-ask spread.
    A tight spread suggests high liquidity (bullish), a wide spread suggests low liquidity (bearish).

    :param metrics: A dictionary with 'avg_spread_percent'.
    :return: 1 for BUY, -1 for SELL, 0 for NEUTRAL.
    """
    avg_spread = metrics.get('avg_spread_percent')

    if avg_spread is None:
        return 0

    # If spread is very tight (< 0.1%), it's a sign of a healthy, liquid market
    if avg_spread < 0.1:
        return 1 # BUY
    # If spread is very wide (> 1%), it's a sign of low liquidity and high risk
    elif avg_spread > 1.0:
        return -1 # SELL

    return 0 # NEUTRAL
