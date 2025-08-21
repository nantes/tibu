import numpy as np
import pandas as pd

def analyze_order_book(order_book: dict, std_dev_multiplier: float = 2.0) -> dict:
    """
    Analyzes order book data to find significant liquidity walls.

    :param order_book: A dictionary with 'bids' and 'asks' lists.
    :param std_dev_multiplier: How many standard deviations above the mean volume
                               a level must be to be considered a 'wall'.
    :return: A dictionary containing the price levels of significant buy and sell walls.
    """
    if not order_book or 'bids' not in order_book or 'asks' not in order_book:
        return {'buy_walls': [], 'sell_walls': []}

    try:
        # Convert to DataFrame for easier analysis
        bids_df = pd.DataFrame(order_book['bids'], columns=['price', 'volume', 'timestamp'])
        asks_df = pd.DataFrame(order_book['asks'], columns=['price', 'volume', 'timestamp'])

        # Convert columns to numeric types
        bids_df[['price', 'volume']] = bids_df[['price', 'volume']].apply(pd.to_numeric)
        asks_df[['price', 'volume']] = asks_df[['price', 'volume']].apply(pd.to_numeric)

        # Calculate volume thresholds for identifying walls
        # Use ddof=0 to handle cases with only one order level, where std would be NaN
        bid_volume_threshold = bids_df['volume'].mean() + (bids_df['volume'].std(ddof=0) * std_dev_multiplier)
        ask_volume_threshold = asks_df['volume'].mean() + (asks_df['volume'].std(ddof=0) * std_dev_multiplier)

        # Find the walls
        buy_walls = bids_df[bids_df['volume'] >= bid_volume_threshold]['price'].tolist()
        sell_walls = asks_df[asks_df['volume'] >= ask_volume_threshold]['price'].tolist()

        return {'buy_walls': buy_walls, 'sell_walls': sell_walls}

    except (TypeError, KeyError, ValueError) as e:
        print(f"Error analyzing order book data: {e}")
        return {'buy_walls': [], 'sell_walls': []}


def get_microstructure_signal(metrics: dict, current_price: float, proximity_percent: float = 1.0) -> int:
    """
    Generates a signal if the current price is close to a liquidity wall.

    :param metrics: A dictionary from analyze_order_book with 'buy_walls' and 'sell_walls'.
    :param current_price: The current market price of the asset.
    :param proximity_percent: How close (in %) the price must be to a wall to trigger a signal.
    :return: 1 for BUY, -1 for SELL, 0 for NEUTRAL.
    """
    buy_walls = metrics.get('buy_walls', [])
    sell_walls = metrics.get('sell_walls', [])

    if not current_price:
        return 0

    # Check for proximity to buy walls (support)
    for wall_price in buy_walls:
        # If price is slightly above a large buy wall, it's a potential bounce point
        if wall_price < current_price and (current_price - wall_price) / wall_price * 100 <= proximity_percent:
            return 1 # BUY

    # Check for proximity to sell walls (resistance)
    for wall_price in sell_walls:
        # If price is slightly below a large sell wall, it's a potential rejection point
        if wall_price > current_price and (wall_price - current_price) / current_price * 100 <= proximity_percent:
            return -1 # SELL

    return 0 # NEUTRAL
