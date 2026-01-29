import numpy as np
import logging
from typing import Dict, List, Optional

# Use a relative import to correctly locate data_fetcher within the same package.
from .data_fetcher import get_order_book_depth

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class LiquidityAnalyzer:
    """
    Analyzes order book depth to identify significant liquidity walls and generate trading signals.
    Now includes Volume Order Imbalance (VOI) analysis to track liquidity changes over time.
    """
    def __init__(self, std_dev_multiplier: float = 2.5, proximity_percent: float = 0.05, voi_change_threshold: float = 0.05):
        """
        Initializes the analyzer with configurable parameters.

        Args:
            std_dev_multiplier (float): The number of standard deviations above the mean volume
                                        to be considered a 'wall'.
            proximity_percent (float): The percentage range around the current price to scan
                                       for walls (e.g., 0.05 for 5%).
            voi_change_threshold (float): The percentage change in volume required to trigger a VOI signal.
        """
        if std_dev_multiplier <= 0 or proximity_percent <= 0:
            raise ValueError("Configuration parameters must be positive.")
        self.std_dev_multiplier = std_dev_multiplier
        self.proximity_percent = proximity_percent
        self.voi_change_threshold = voi_change_threshold
        self.previous_state = None
        logger.info(f"LiquidityAnalyzer initialized with std_dev={std_dev_multiplier}, prox={proximity_percent}, voi_thresh={voi_change_threshold}")

    def _calculate_dynamic_threshold(self, bids: List[List[float]], asks: List[List[float]], percentile: int = 95) -> float:
        """
        Calculates a dynamic volume threshold using a percentile-based method, which is more robust
        to outliers than a standard deviation-based approach.

        Args:
            bids (List[List[float]]): A list of bid orders [price, volume].
            asks (List[List[float]]): A list of ask orders [price, volume].
            percentile (int): The percentile to use for the threshold (e.g., 95 for top 5%).

        Returns:
            float: The calculated volume threshold.
        """
        volumes = [order[1] for order in bids] + [order[1] for order in asks]
        if not volumes:
            return 0.0

        threshold = np.percentile(volumes, percentile)
        logger.debug(f"Calculated dynamic threshold using {percentile}th percentile: {threshold:.4f}")
        return threshold

    def _calculate_aggregated_volume(self, orders: List[List[float]], price_limit: float, is_bid: bool) -> float:
        """
        Calculates the total volume of orders up to a certain price limit.
        """
        total_vol = 0.0
        for price, vol in orders:
            if is_bid:
                if price >= price_limit:
                    total_vol += vol
            else:
                if price <= price_limit:
                    total_vol += vol
        return total_vol

    def analyze_order_flow(self, order_book: Dict[str, List[List[float]]], current_price: float) -> int:
        """
        Analyzes the change in order book volume (Volume Order Imbalance) to detect accumulation or distribution.

        Args:
            order_book (Dict): The order book data.
            current_price (float): The current market price.

        Returns:
            int: 1 for Bullish (Accumulation), -1 for Bearish (Distribution), 0 for NEUTRAL.
        """
        bids = order_book.get('bids', [])
        asks = order_book.get('asks', [])

        if not bids or not asks:
            return 0

        # Calculate aggregated volume within the proximity range
        bid_limit = current_price * (1 - self.proximity_percent)
        ask_limit = current_price * (1 + self.proximity_percent)

        current_bid_vol = self._calculate_aggregated_volume(bids, bid_limit, is_bid=True)
        current_ask_vol = self._calculate_aggregated_volume(asks, ask_limit, is_bid=False)

        current_state = {
            'bid_vol': current_bid_vol,
            'ask_vol': current_ask_vol,
            'price': current_price
        }

        if self.previous_state is None:
            logger.info("Initializing VOI state. Waiting for next cycle to compare.")
            self.previous_state = current_state
            return 0

        # Calculate Deltas
        prev_bid_vol = self.previous_state['bid_vol']
        prev_ask_vol = self.previous_state['ask_vol']
        prev_price = self.previous_state['price']

        # Prevent division by zero
        bid_change_pct = (current_bid_vol - prev_bid_vol) / prev_bid_vol if prev_bid_vol > 0 else 0
        ask_change_pct = (current_ask_vol - prev_ask_vol) / prev_ask_vol if prev_ask_vol > 0 else 0
        price_change_pct = (current_price - prev_price) / prev_price if prev_price > 0 else 0

        signal = 0

        logger.info(f"VOI Analysis: BidVolΔ={bid_change_pct:.2%}, AskVolΔ={ask_change_pct:.2%}, PriceΔ={price_change_pct:.2%}")

        # Logic 1: Bullish Accumulation (Bid Support Growing while Price is Flat/Down)
        if bid_change_pct > self.voi_change_threshold and price_change_pct <= 0.001:
            logger.info("VOI Signal: Bullish Accumulation detected (Bid Walls Growing).")
            signal = 1

        # Logic 2: Bearish Distribution (Ask Resistance Growing while Price is Flat/Up)
        elif ask_change_pct > self.voi_change_threshold and price_change_pct >= -0.001:
            logger.info("VOI Signal: Bearish Distribution detected (Ask Walls Growing).")
            signal = -1

        # Update state for next cycle
        self.previous_state = current_state
        return signal

    def analyze_liquidity_walls(self, order_book: Dict[str, List[List[float]]], current_price: float) -> int:
        """
        Analyzes the order book for liquidity walls and generates a signal.

        Args:
            order_book (Dict): The order book data with 'bids' and 'asks'.
            current_price (float): The current market price.

        Returns:
            int: 1 for BUY (approaching support), -1 for SELL (approaching resistance), 0 for NEUTRAL.
        """
        bids = order_book.get('bids', [])
        asks = order_book.get('asks', [])

        if not bids or not asks:
            logger.warning("Cannot analyze liquidity: order book data is missing or empty.")
            return 0

        threshold = self._calculate_dynamic_threshold(bids, asks)
        if threshold == 0.0:
            logger.warning("Cannot analyze liquidity: volume data is empty.")
            return 0

        price_range_min = current_price * (1 - self.proximity_percent)
        price_range_max = current_price * (1 + self.proximity_percent)

        # Find significant bid walls (support) below the current price
        support_walls = [b for b in bids if b[0] < current_price and b[1] > threshold and b[0] >= price_range_min]

        # Find significant ask walls (resistance) above the current price
        resistance_walls = [a for a in asks if a[0] > current_price and a[1] > threshold and a[0] <= price_range_max]

        # Find the closest walls
        closest_support = max(support_walls, key=lambda x: x[0]) if support_walls else None
        closest_resistance = min(resistance_walls, key=lambda x: x[0]) if resistance_walls else None

        if closest_support:
            logger.info(f"Found significant support wall: Volume {closest_support[1]:.2f} at Price {closest_support[0]:.2f}")
        if closest_resistance:
            logger.info(f"Found significant resistance wall: Volume {closest_resistance[1]:.2f} at Price {closest_resistance[0]:.2f}")

        # Generate signal based on which wall is 'closer' proportionally
        if not closest_support and not closest_resistance:
            logger.info("No significant liquidity walls found in proximity.")
            return 0

        if closest_support and not closest_resistance:
            logger.info("Signal: BUY (approaching support).")
            return 1

        if not closest_support and closest_resistance:
            logger.info("Signal: SELL (approaching resistance).")
            return -1

        if closest_support and closest_resistance:
            # Decide which wall is more 'imminent'
            support_gap = (current_price - closest_support[0]) / current_price
            resistance_gap = (closest_resistance[0] - current_price) / current_price

            if support_gap < resistance_gap:
                logger.info(f"Signal: BUY (support is closer, gap={support_gap:.4%}).")
                return 1
            else:
                logger.info(f"Signal: SELL (resistance is closer, gap={resistance_gap:.4%}).")
                return -1

        return 0 # Should not be reached, but as a fallback.


if __name__ == '__main__':
    logger.info("--- Running Liquidity Analyzer Test ---")

    # 1. Fetch real order book data
    pair_to_test = 'BTC/USD'
    order_book = get_order_book_depth(pair_to_test)

    if not order_book or not order_book['bids'] or not order_book['asks']:
        logger.error("Failed to fetch order book for testing. Exiting.")
    else:
        # 2. Simulate a current price (midpoint of best bid and ask)
        best_bid = order_book['bids'][0][0]
        best_ask = order_book['asks'][0][0]
        mid_price = (best_bid + best_ask) / 2
        logger.info(f"Testing with pair: {pair_to_test}, Best Bid: {best_bid}, Best Ask: {best_ask}, Mid Price: {mid_price}")

        # 3. Create analyzer instance and run analysis
        # Using a higher multiplier for testing to find more significant walls
        analyzer = LiquidityAnalyzer(std_dev_multiplier=3.0, proximity_percent=0.05)

        # Test Case 1: Price is exactly the mid-price
        logger.info("\n--- Test Case 1: Analyzing at Mid-Price ---")
        signal = analyzer.analyze_liquidity_walls(order_book, mid_price)
        logger.info(f"Generated Signal: {signal}")

        # Test Case 2: VOI Test - Increase Bid Volume
        logger.info("\n--- Test Case 2: VOI Analysis (Increasing Bids) ---")
        analyzer.analyze_order_flow(order_book, mid_price) # Initialize state

        # Fake increase in bids
        new_book = order_book.copy()
        new_bids = [[b[0], b[1] * 1.2] for b in order_book['bids']] # 20% increase
        new_book['bids'] = new_bids

        signal_voi = analyzer.analyze_order_flow(new_book, mid_price) # Should be 1
        logger.info(f"VOI Signal (Expected 1): {signal_voi}")
