import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np

from src.correlation.analyzer import EcosystemAnalyzer

class TestEcosystemAnalyzer(unittest.TestCase):

    def mock_config(self, context_assets, macro_assets=[], corr_thresh=0.7, div_thresh=-0.5):
        """Helper to create a mock ConfigManager."""
        config_manager_mock = MagicMock()
        config_manager_mock.get_ecosystem_params.return_value = {
            'context_assets': context_assets,
            'macro_assets': macro_assets,
            'correlation_threshold': corr_thresh,
            'divergence_threshold': div_thresh,
            'history_limit': 100,
            'history_interval': '1h'
        }
        config_manager_mock.get_target_slug.return_value = 'bitcoin'
        config_manager_mock.get_symbol_mapping.return_value = {
            'bitcoin': {'mexc': 'BTCUSDT'}
        }
        return config_manager_mock

    def create_series(self, values):
        """Helper to create a series with DatetimeIndex."""
        idx = pd.date_range(start='2021-01-01', periods=len(values), freq='h', tz='UTC')
        return pd.Series(values, index=idx)

    @patch('src.correlation.analyzer.get_macro_history')
    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_generate_signal_strong_correlation(self, MockConfigManager, mock_get_price_history, mock_get_macro_history):
        """Test for a strong positive correlation, expecting a +1 signal."""
        # Setup Mocks
        MockConfigManager.return_value = self.mock_config(['ETHUSDT', 'SOLUSDT'])

        main_asset_history = self.create_series(np.linspace(100, 150, 100))
        eth_history = self.create_series(np.linspace(200, 280, 100)) # Strong positive correlation
        sol_history = self.create_series(np.linspace(50, 90, 100))   # Strong positive correlation

        mock_get_price_history.side_effect = [main_asset_history, eth_history, sol_history]
        mock_get_macro_history.return_value = pd.Series(dtype=float)

        # Test
        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()
        self.assertEqual(signal, 1)

    @patch('src.correlation.analyzer.get_macro_history')
    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_generate_signal_divergence(self, MockConfigManager, mock_get_price_history, mock_get_macro_history):
        """Test for a strong negative correlation (divergence), expecting a -1 signal."""
        # Setup Mocks
        MockConfigManager.return_value = self.mock_config(['ETHUSDT', 'SOLUSDT'])

        main_asset_history = self.create_series(np.linspace(100, 150, 100))
        eth_history = self.create_series(np.linspace(280, 200, 100)) # Strong negative correlation
        sol_history = self.create_series(np.linspace(90, 50, 100))   # Strong negative correlation

        mock_get_price_history.side_effect = [main_asset_history, eth_history, sol_history]

        # Test
        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()
        self.assertEqual(signal, -1)

    @patch('src.correlation.analyzer.get_macro_history')
    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_generate_signal_neutral(self, MockConfigManager, mock_get_price_history, mock_get_macro_history):
        """Test for a neutral/mixed correlation, expecting a 0 signal."""
        # Setup Mocks
        MockConfigManager.return_value = self.mock_config(['ETHUSDT', 'SOLUSDT'])

        main_asset_history = self.create_series(np.linspace(100, 150, 100))
        eth_history = self.create_series(np.random.rand(100) * 50 + 200) # No correlation
        sol_history = self.create_series(np.linspace(50, 90, 100))      # Positive correlation

        mock_get_price_history.side_effect = [main_asset_history, eth_history, sol_history]

        # Test
        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()
        self.assertEqual(signal, 0)

    @patch('src.correlation.analyzer.ConfigManager')
    def test_no_context_assets(self, MockConfigManager):
        """Test that the signal is 0 if no context assets are configured."""
        # Setup Mocks
        MockConfigManager.return_value = self.mock_config([], []) # Empty list of assets

        # Test
        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()
        self.assertEqual(signal, 0)

    @patch('src.correlation.analyzer.get_macro_history')
    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_api_error_graceful_handling(self, MockConfigManager, mock_get_price_history, mock_get_macro_history):
        """Test that the analyzer handles API errors gracefully and returns 0."""
        # Setup Mocks
        MockConfigManager.return_value = self.mock_config(['ETHUSDT', 'SOLUSDT'])

        main_asset_history = self.create_series(np.linspace(100, 150, 100))
        # Simulate an API error by returning an empty Series
        eth_history_error = pd.Series(dtype=float)
        sol_history = self.create_series(np.linspace(50, 90, 100))

        mock_get_price_history.side_effect = [main_asset_history, eth_history_error, sol_history]

        # Test
        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()
        # The analyzer should skip the failed asset and calculate based on the successful one.
        # In this case, the single successful correlation is ~1.0, so the signal should be 1.
        self.assertEqual(signal, 1)

        # Test case where ALL context assets fail
        mock_get_price_history.side_effect = [main_asset_history, pd.Series(dtype=float), pd.Series(dtype=float)]
        signal = analyzer.generate_signal()
        self.assertEqual(signal, 0, "Should return 0 if all context assets fail")

    @patch('src.correlation.analyzer.get_macro_history')
    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_macro_correlation_and_dxy_inversion(self, MockConfigManager, mock_get_price_history, mock_get_macro_history):
        """Test macro assets correlation and DXY inversion logic."""
        # Setup Mocks
        # 'SPX' (positive corr expected) and 'DX-Y.NYB' (negative corr expected, but inverted to positive)
        MockConfigManager.return_value = self.mock_config([], macro_assets=['^GSPC', 'DX-Y.NYB'])

        main_asset_history = self.create_series(np.linspace(100, 200, 100)) # Up trend
        spx_history = self.create_series(np.linspace(3000, 3100, 100))     # Up trend (Positive Corr)
        dxy_history = self.create_series(np.linspace(100, 90, 100))        # Down trend (Negative Corr)

        # When DXY is inversely correlated with BTC, it is considered "aligned" (Risk On).
        # We invert DXY correlation. So -1 becomes +1.

        mock_get_price_history.return_value = main_asset_history
        mock_get_macro_history.side_effect = [spx_history, dxy_history]

        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()

        # SPX corr = +1
        # DXY corr = -1 (raw) -> Inverted = +1
        # Avg corr = 1
        self.assertEqual(signal, 1)
