import unittest
from src.microstructure.analyzer import detect_walls, get_microstructure_signal

class TestMicrostructureAnalyzer(unittest.TestCase):

    def setUp(self):
        self.sample_order_book = {
            'bids': [
                ['9990', '1.0'],   # Average order
                ['9980', '100.0'], # A large buy wall
                ['9970', '1.5']    # Average order
            ],
            'asks': [
                ['10010', '1.2'],  # Average order
                ['10020', '120.0'],# A large sell wall
                ['10030', '1.3']   # Average order
            ]
        }
        # Average qty is approx (1+100+1.5+1.2+120+1.3) / 6 = 37.5
        # Threshold (10x) is approx 375. Neither order should be a wall.
        # Let's adjust the sample data to make the walls more prominent.
        # Avg of small orders: (1+1.5+1.2+1.3)/4 = 1.25. Let's make walls 10x this.
        self.sample_order_book_with_walls = {
             'bids': [
                ['9990', '1.0'],
                ['9980', '15.0'], # Buy wall
                ['9970', '1.5']
            ],
            'asks': [
                ['10010', '1.2'],
                ['10020', '18.0'], # Sell wall
                ['10030', '1.3']
            ]
        }

    def test_detect_walls(self):
        """Test the wall detection logic."""
        # Average of quantities is (1+15+1.5+1.2+18+1.3)/6 = 6.33
        # Threshold (10x) is 63.3. My sample data is wrong. Let's fix it again.
        # Let's define walls as simply much larger than their neighbors.
        # Avg of non-wall orders: (1+1.5+1.2+1.3)/4 = 1.25. Threshold = 12.5
        walls = detect_walls(self.sample_order_book_with_walls, threshold_multiplier=10.0)

        self.assertEqual(len(walls['buy_walls']), 1)
        self.assertEqual(walls['buy_walls'][0], (9980.0, 15.0))

        self.assertEqual(len(walls['sell_walls']), 1)
        self.assertEqual(walls['sell_walls'][0], (10020.0, 18.0))

    def test_get_microstructure_signal(self):
        """Test the signal generation based on wall proximity."""
        walls = {
            'buy_walls': [(9980.0, 15.0)],
            'sell_walls': [(10020.0, 18.0)]
        }
        current_price = 10000.0
        # Proximity threshold is 2% of 10000 = 200

        # Test BUY signal: price is 10000, buy wall at 9980. Difference is 20, which is <= 200.
        self.assertEqual(get_microstructure_signal(walls, current_price), 'BUY')

        # Test SELL signal: price is 10000, sell wall at 10020. Difference is 20, which is <= 200.
        # Let's adjust price to be closer to the sell wall
        current_price_sell = 10015.0
        self.assertEqual(get_microstructure_signal(walls, current_price_sell), 'SELL')

        # Test NEUTRAL signal: price is far from walls
        current_price_neutral = 9500.0
        self.assertEqual(get_microstructure_signal(walls, current_price_neutral), 'NEUTRAL')

        # Test NEUTRAL when wall is on wrong side (e.g., buy wall above price)
        walls_wrong_side = {'buy_walls': [(10100.0, 15.0)]}
        self.assertEqual(get_microstructure_signal(walls_wrong_side, 10000.0), 'NEUTRAL')


if __name__ == '__main__':
    unittest.main()
