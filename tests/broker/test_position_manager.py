import unittest
import pandas as pd
import os
import shutil
from unittest.mock import patch, MagicMock
from src.broker.position_manager import check_and_update_trades
from src.config.manager import ConfigManager

class TestPositionManager(unittest.TestCase):

    def setUp(self):
        self.test_dir = 'tests/temp_test_data'
        os.makedirs(self.test_dir, exist_ok=True)
        self.test_log_path = os.path.join(self.test_dir, 'test_log.csv')

        # Create a mock ConfigManager that can be configured per test
        self.mock_config_manager = MagicMock(spec=ConfigManager)

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def run_test_for_outcome(self, decision, entry_price, current_price, expected_outcome, paper_mode, should_place_order):
        """Helper function to run a standard test case."""
        # Configure the mock ConfigManager for this specific test run
        self.mock_config_manager.is_paper_trading_mode.return_value = paper_mode
        self.mock_config_manager.get_target_slug.return_value = 'bitcoin'

        initial_quantity = 0.01
        initial_data = {
            'timestamp': ['2023-01-01'], 'decision': [decision], 'outcome': ['PENDING'],
            'entry_price': [entry_price], 'quantity': [initial_quantity],
            'narrative': [1], 'technical': [1], 'sentiment': [1],
            'derivatives': [1], 'microstructure': [1]
        }
        pd.DataFrame(initial_data).to_csv(self.test_log_path, index=False)

        with patch('src.broker.position_manager.place_order') as mock_place_order:
            mock_place_order.return_value = {'orderId': '12345'}

            # Pass the mock config manager to the function
            check_and_update_trades(current_price, self.mock_config_manager, filepath=self.test_log_path)

            if should_place_order:
                mock_place_order.assert_called_once()
                # Check that the symbol was correctly constructed
                self.assertEqual(mock_place_order.call_args[1]['symbol'], 'BTCUSDT')
            else:
                mock_place_order.assert_not_called()

        result_df = pd.read_csv(self.test_log_path)
        self.assertEqual(result_df.loc[0, 'outcome'], expected_outcome)

    def test_update_long_trade_to_win_real_mode(self):
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 105.0, 'WIN', paper_mode=False, should_place_order=True)

    def test_update_long_trade_to_loss_real_mode(self):
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 98.0, 'LOSS', paper_mode=False, should_place_order=True)

    def test_update_short_trade_to_win_real_mode(self):
        self.run_test_for_outcome('EXECUTE_SHORT', 100.0, 95.0, 'WIN', paper_mode=False, should_place_order=True)

    def test_update_short_trade_to_loss_real_mode(self):
        self.run_test_for_outcome('EXECUTE_SHORT', 100.0, 102.0, 'LOSS', paper_mode=False, should_place_order=True)

    def test_no_update_if_no_target_hit(self):
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 101.0, 'PENDING', paper_mode=False, should_place_order=False)

    def test_paper_mode_does_not_place_order(self):
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 105.0, 'WIN', paper_mode=True, should_place_order=False)

if __name__ == '__main__':
    unittest.main()
