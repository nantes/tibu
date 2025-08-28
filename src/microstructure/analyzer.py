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
    """
    def __init__(self, std_dev_multiplier: float = 2.5, proximity_percent: float = 0.05):
        """
        Initializes the analyzer with configurable parameters.

        Args:
            std_dev_multiplier (float): The number of standard deviations above the mean volume
                                        to be considered a 'wall'.
            proximity_percent (float): The percentage range around the current price to scan
                                       for walls (e.g., 0.05 for 5%).
        """
        if std_dev_multiplier <= 0 or proximity_percent <= 0:
            raise ValueError("Configuration parameters must be positive.")
        self.std_dev_multiplier = std_dev_multiplier
        self.proximity_percent = proximity_percent
        logger.info(f"LiquidityAnalyzer initialized with std_dev_multiplier={std_dev_multiplier}, proximity_percent={proximity_percent}")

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

        # Test Case 2: Price is very close to a potential support
        # We'll find a large bid and set the price just above it.
        try:
            volumes = np.array([b[1] for b in order_book['bids']])
            if len(volumes) > 0:
                big_bid_volume = np.percentile(volumes, 95) # Find a 95th percentile volume
                potential_supports = [b for b in order_book['bids'] if b[1] >= big_bid_volume]
                if potential_supports:
                    target_support = potential_supports[0]
                    test_price_support = target_support[0] * 1.0001 # 0.01% above the support
                    logger.info(f"\n--- Test Case 2: Simulating price near support at {target_support[0]} ---")
                    logger.info(f"Setting test price to {test_price_support}")
                    signal_support = analyzer.analyze_liquidity_walls(order_book, test_price_support)
                    logger.info(f"Generated Signal (near support): {signal_support}")
        except IndexError:
            logger.warning("Could not run Test Case 2 due to insufficient data.")

        # Test Case 3: Price is very close to a potential resistance
        try:
            volumes = np.array([a[1] for a in order_book['asks']])
            if len(volumes) > 0:
                big_ask_volume = np.percentile(volumes, 95) # Find a 95th percentile volume
                potential_resistances = [a for a in order_book['asks'] if a[1] >= big_ask_volume]
                if potential_resistances:
                    target_resistance = potential_resistances[0]
                    test_price_resistance = target_resistance[0] * 0.9999 # 0.01% below the resistance
                    logger.info(f"\n--- Test Case 3: Simulating price near resistance at {target_resistance[0]} ---")
                    logger.info(f"Setting test price to {test_price_resistance}")
                    signal_resistance = analyzer.analyze_liquidity_walls(order_book, test_price_resistance)
                    logger.info(f"Generated Signal (near resistance): {signal_resistance}")
        except IndexError:
            logger.warning("Could not run Test Case 3 due to insufficient data.")
