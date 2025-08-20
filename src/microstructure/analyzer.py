import numpy as np

def detect_walls(order_book: dict, threshold_multiplier: float = 10.0) -> dict:
    """
    Detects significant buy or sell walls in an order book.
    Uses median for robust outlier detection.
    """
    walls = {'buy_walls': [], 'sell_walls': []}
    if not order_book or not order_book.get('bids') or not order_book.get('asks'):
        return walls

    try:
        bid_qtys = [float(bid[1]) for bid in order_book['bids']]
        ask_qtys = [float(ask[1]) for ask in order_book['asks']]
    except (ValueError, TypeError):
        return walls

    if not bid_qtys or not ask_qtys:
        return walls

    # Use median instead of mean for robustness against outliers (the walls themselves)
    median_qty = np.median(bid_qtys + ask_qtys)
    qty_threshold = median_qty * threshold_multiplier

    for price, qty_str in order_book['bids']:
        qty = float(qty_str)
        if qty >= qty_threshold:
            walls['buy_walls'].append((float(price), qty))

    for price, qty_str in order_book['asks']:
        qty = float(qty_str)
        if qty >= qty_threshold:
            walls['sell_walls'].append((float(price), qty))

    return walls

def get_microstructure_signal(walls: dict, current_price: float, proximity_percent: float = 2.0) -> int:
    """
    Generates a signal based on the proximity of the *closest* detected wall.
    :return: 1 for BUY, -1 for SELL, 0 for NEUTRAL.
    """
    if not walls or current_price == 0:
        return 0 # NEUTRAL

    proximity_threshold = (proximity_percent / 100.0) * current_price

    closest_buy_wall_dist = float('inf')
    closest_sell_wall_dist = float('inf')

    # Find distance to the closest valid buy wall
    for price, qty in walls.get('buy_walls', []):
        if price < current_price:
            dist = current_price - price
            if dist < closest_buy_wall_dist:
                closest_buy_wall_dist = dist

    # Find distance to the closest valid sell wall
    for price, qty in walls.get('sell_walls', []):
        if price > current_price:
            dist = price - current_price
            if dist < closest_sell_wall_dist:
                closest_sell_wall_dist = dist

    # Decide based on which wall is closer, if any are within the proximity threshold.
    # In case of a tie, prefer the buy wall signal.
    if closest_buy_wall_dist <= proximity_threshold and closest_buy_wall_dist <= closest_sell_wall_dist:
        return 1 # BUY
    elif closest_sell_wall_dist <= proximity_threshold and closest_sell_wall_dist < closest_buy_wall_dist:
        return -1 # SELL

    return 0 # NEUTRAL
