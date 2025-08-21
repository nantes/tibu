import unittest
from src.microstructure.analyzer import analyze_order_book, get_microstructure_signal

class TestMicrostructureAnalyzer(unittest.TestCase):

    def setUp(self):
        """Set up a sample order book for testing."""
        self.sample_order_book = {
            'asks': [
                ['50200', '5', 1], ['50300', '1', 2], ['50400', '100', 3] # Sell wall at 50400
            ],
            'bids': [
                ['49800', '200', 4], ['49700', '2', 5], ['49600', '3', 6] # Buy wall at 49800
            ]
        }

    def test_analyze_order_book(self):
        """Test the identification of liquidity walls."""
        # Use a low std dev multiplier to ensure the large orders are detected as walls
        metrics = analyze_order_book(self.sample_order_book, std_dev_multiplier=1.0)
        self.assertIn(50400.0, metrics['sell_walls'])
        self.assertIn(49800.0, metrics['buy_walls'])
        self.assertEqual(len(metrics['sell_walls']), 1)
        self.assertEqual(len(metrics['buy_walls']), 1)

    def test_get_microstructure_signal(self):
        """Test the signal generation based on proximity to walls."""
        walls = {'buy_walls': [49800.0], 'sell_walls': [50400.0]}
        # Use a tighter proximity for more precise testing
        proximity = 0.5 # 0.5%

        # Test BUY signal (price is ~0.2% above a buy wall)
        buy_price = 49900.0
        self.assertEqual(get_microstructure_signal(walls, buy_price, proximity_percent=proximity), 1)

        # Test SELL signal (price is ~0.2% below a sell wall)
        sell_price = 50300.0
        self.assertEqual(get_microstructure_signal(walls, sell_price, proximity_percent=proximity), -1)

        # Test NEUTRAL signal (price is ~0.6% away from walls, outside our 0.5% proximity)
        neutral_price = 50100.0
        self.assertEqual(get_microstructure_signal(walls, neutral_price, proximity_percent=proximity), 0)

        # Test NEUTRAL signal (no walls detected)
        no_walls = {'buy_walls': [], 'sell_walls': []}
        self.assertEqual(get_microstructure_signal(no_walls, 50000.0), 0)

if __name__ == '__main__':
    unittest.main()
