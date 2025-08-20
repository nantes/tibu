import unittest
import pandas as pd
import os
import shutil
from unittest.mock import patch
from src.broker.position_manager import check_and_update_trades

class TestPositionManager(unittest.TestCase):

    def setUp(self):
        self.test_dir = 'tests/temp_test_data'
        os.makedirs(self.test_dir, exist_ok=True)
        self.test_log_path = os.path.join(self.test_dir, 'test_log.csv')

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def run_test_for_outcome(self, decision, entry_price, current_price, expected_outcome, should_place_order=True):
        """Helper function to run a standard test case."""
        initial_quantity = 0.01
        # 1. Create the initial state in the temp CSV
        initial_data = {
            'timestamp': ['2023-01-01'], 'decision': [decision], 'outcome': ['PENDING'],
            'entry_price': [entry_price], 'quantity': [initial_quantity],
            'signal_narrative': ['BUY'], 'signal_technical': ['BUY'], 'signal_sentiment': ['BUY'],
            'signal_derivatives': ['BUY'], 'signal_microstructure': ['BUY']
        }
        pd.DataFrame(initial_data).to_csv(self.test_log_path, index=False)

        # 2. Mock the broker call and run the function
        with patch('src.broker.position_manager.place_order') as mock_place_order:
            mock_place_order.return_value = {'orderId': '12345'}

            check_and_update_trades(current_price, filepath=self.test_log_path)

            # 3. Assertions
            if should_place_order:
                self.assertTrue(mock_place_order.called)
                call_args = mock_place_order.call_args[1]
                expected_side = 'SELL' if decision == 'EXECUTE_LONG' else 'BUY'
                self.assertEqual(call_args['side'], expected_side)
                self.assertEqual(call_args['quantity'], initial_quantity)
            else:
                self.assertFalse(mock_place_order.called)

        # 4. Read the result from the file and assert the outcome
        result_df = pd.read_csv(self.test_log_path)
        self.assertEqual(result_df.loc[0, 'outcome'], expected_outcome)

    def test_update_long_trade_to_win(self):
        """Test that a pending LONG trade is closed and updated to WIN."""
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 105.0, 'WIN')

    def test_update_long_trade_to_loss(self):
        """Test that a pending LONG trade is closed and updated to LOSS."""
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 98.0, 'LOSS')

    def test_update_short_trade_to_win(self):
        """Test that a pending SHORT trade is closed and updated to WIN."""
        self.run_test_for_outcome('EXECUTE_SHORT', 100.0, 95.0, 'WIN')

    def test_update_short_trade_to_loss(self):
        """Test that a pending SHORT trade is closed and updated to LOSS."""
        self.run_test_for_outcome('EXECUTE_SHORT', 100.0, 102.0, 'LOSS')

    def test_no_update_if_no_target_hit(self):
        """Test that no update or close happens if TP/SL targets are not hit."""
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 101.0, 'PENDING', should_place_order=False)

if __name__ == '__main__':
    unittest.main()
