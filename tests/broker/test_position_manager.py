import unittest
import pandas as pd
import os
import shutil
from src.broker.position_manager import check_and_update_trades

class TestPositionManager(unittest.TestCase):

    def setUp(self):
        self.test_dir = 'tests/temp_test_data'
        os.makedirs(self.test_dir, exist_ok=True)
        self.test_log_path = os.path.join(self.test_dir, 'test_log.csv')

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def run_test_for_outcome(self, decision, entry_price, current_price, expected_outcome):
        """Helper function to run a standard test case."""
        # 1. Create the initial state in the temp CSV
        initial_data = {
            'timestamp': ['2023-01-01'], 'decision': [decision], 'outcome': ['PENDING'],
            'entry_price': [entry_price], 'signal_narrative': ['BUY']
        }
        pd.DataFrame(initial_data).to_csv(self.test_log_path, index=False)

        # 2. Run the function under test
        check_and_update_trades(current_price, filepath=self.test_log_path)

        # 3. Read the result and assert
        result_df = pd.read_csv(self.test_log_path)
        self.assertEqual(result_df.loc[0, 'outcome'], expected_outcome)

    def test_update_long_trade_to_win(self):
        """Test that a pending LONG trade is updated to WIN on take profit."""
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 105.0, 'WIN')

    def test_update_long_trade_to_loss(self):
        """Test that a pending LONG trade is updated to LOSS on stop loss."""
        self.run_test_for_outcome('EXECUTE_LONG', 100.0, 98.0, 'LOSS')

    def test_update_short_trade_to_win(self):
        """Test that a pending SHORT trade is updated to WIN on take profit."""
        self.run_test_for_outcome('EXECUTE_SHORT', 100.0, 95.0, 'WIN')

    def test_update_short_trade_to_loss(self):
        """Test that a pending SHORT trade is updated to LOSS on stop loss."""
        self.run_test_for_outcome('EXECUTE_SHORT', 100.0, 102.0, 'LOSS')

    def test_no_update_if_no_target_hit(self):
        """Test that no update happens if TP/SL targets are not hit."""
        # For this test, we check the file content directly to ensure it's unchanged.
        initial_content = "timestamp,decision,outcome,entry_price\n2023-01-01,EXECUTE_LONG,PENDING,100"
        with open(self.test_log_path, 'w') as f:
            f.write(initial_content)

        check_and_update_trades(101.0, filepath=self.test_log_path)

        with open(self.test_log_path, 'r') as f:
            final_content = f.read().strip()

        self.assertEqual(initial_content, final_content)

if __name__ == '__main__':
    unittest.main()
