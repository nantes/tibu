import unittest
import pandas as pd
import numpy as np
from src.analysis import calculate_sma

class TestAnalysis(unittest.TestCase):

    def setUp(self):
        """Set up a sample DataFrame for testing."""
        self.data = {
            'Close': [10, 12, 14, 16, 18, 20]
        }
        self.df = pd.DataFrame(self.data)

    def test_calculate_sma(self):
        """Test the SMA calculation is correct."""
        window = 3
        df_with_sma = calculate_sma(self.df.copy(), window)

        # Expected SMA values
        expected_sma = pd.Series([np.nan, np.nan, 12.0, 14.0, 16.0, 18.0], name=f'SMA_{window}')

        # Check if the SMA column exists
        self.assertIn(f'SMA_{window}', df_with_sma.columns)

        # Check if the calculated SMA values are correct
        pd.testing.assert_series_equal(df_with_sma[f'SMA_{window}'], expected_sma, check_names=False)

    def test_calculate_sma_empty_df(self):
        """Test SMA calculation on an empty DataFrame."""
        empty_df = pd.DataFrame({'Close': []})
        df_with_sma = calculate_sma(empty_df, 5)
        self.assertTrue(f'SMA_5' in df_with_sma.columns)
        self.assertTrue(df_with_sma[f'SMA_5'].empty)

    def test_calculate_sma_window_larger_than_data(self):
        """Test SMA when window is larger than the number of data points."""
        window = 10
        df_with_sma = calculate_sma(self.df.copy(), window)
        # All SMA values should be NaN
        self.assertTrue(df_with_sma[f'SMA_{window}'].isna().all())


if __name__ == '__main__':
    unittest.main()
