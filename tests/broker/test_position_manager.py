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

    def run_test_for_outcome(self, decision, entry_price, current_price, expected_outcome, paper_mode, should_place_order):
        """Helper function to run a standard test case."""
        initial_quantity = 0.01
        initial_data = {
            'timestamp': ['2023-01-01'], 'decision': [decision], 'outcome': ['PENDING'],
            'entry_price': [entry_price], 'quantity': [initial_quantity],
            'narrative': [1], 'technical': [1], 'sentiment': [1],
            'derivatives': [1], 'microstructure': [1]
        }
        pd.DataFrame(initial_data).to_csv(self.test_log_path, index=False)

        with patch('src.broker.position_manager.is_paper_trading_mode', return_value=paper_mode) as mock_paper_check:
            with patch('src.broker.position_manager.place_order') as mock_place_order:
                mock_place_order.return_value = {'orderId': '12345'}

                check_and_update_trades(current_price, filepath=self.test_log_path)

                if should_place_order:
                    self.assertTrue(mock_place_order.called)
                else:
                    self.assertFalse(mock_place_order.called)

        result_df = pd.read_csv(self.test_log_path)
        self.assertEqual(result_df.loc[0, 'outcome'], expected_outcome)

    def test_update_long_trade_to_win_real_mode(self):
        """Test that a pending LONG trade is closed and updated in REAL mode."""
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 105.0, 'WIN', paper_mode=False, should_place_order=True)

    def test_update_long_trade_to_loss_real_mode(self):
        """Test that a pending LONG trade is closed and updated in REAL mode."""
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 98.0, 'LOSS', paper_mode=False, should_place_order=True)

    def test_update_short_trade_to_win_real_mode(self):
        """Test that a pending SHORT trade is closed and updated in REAL mode."""
        self.run_test_for_outcome('EXECUTE_SHORT', 100.0, 95.0, 'WIN', paper_mode=False, should_place_order=True)

    def test_update_short_trade_to_loss_real_mode(self):
        """Test that a pending SHORT trade is closed and updated in REAL mode."""
        self.run_test_for_outcome('EXECUTE_SHORT', 100.0, 102.0, 'LOSS', paper_mode=False, should_place_order=True)

    def test_no_update_if_no_target_hit(self):
        """Test that no update or close happens if TP/SL targets are not hit."""
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 101.0, 'PENDING', paper_mode=False, should_place_order=False)

    def test_paper_mode_does_not_place_order(self):
        """Test that in paper mode, a trade is updated but no closing order is placed."""
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 105.0, 'WIN', paper_mode=True, should_place_order=False)

if __name__ == '__main__':
    unittest.main()
