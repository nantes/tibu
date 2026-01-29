import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np

from src.correlation.analyzer import EcosystemAnalyzer

class TestEcosystemAnalyzer(unittest.TestCase):

    def mock_config(self, context_assets, corr_thresh=0.7, div_thresh=-0.5):
        """Helper to create a mock ConfigManager."""
        config_manager_mock = MagicMock()
        config_manager_mock.get_ecosystem_params.return_value = {
            'context_assets': context_assets,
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

    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_generate_signal_strong_correlation(self, MockConfigManager, mock_get_price_history):
        """Test for a strong positive correlation, expecting a +1 signal."""
        # Setup Mocks
        MockConfigManager.return_value = self.mock_config(['ETHUSDT', 'SOLUSDT'])

        idx = pd.date_range(start='2023-01-01', periods=100, freq='h', tz='UTC')
        main_asset_history = pd.Series(np.linspace(100, 150, 100), index=idx)
        eth_history = pd.Series(np.linspace(200, 280, 100), index=idx) # Strong positive correlation
        sol_history = pd.Series(np.linspace(50, 90, 100), index=idx)   # Strong positive correlation

        mock_get_price_history.side_effect = [main_asset_history, eth_history, sol_history]

        # Test
        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()
        self.assertEqual(signal, 1)

    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_generate_signal_divergence(self, MockConfigManager, mock_get_price_history):
        """Test for a strong negative correlation (divergence), expecting a -1 signal."""
        # Setup Mocks
        MockConfigManager.return_value = self.mock_config(['ETHUSDT', 'SOLUSDT'])

        idx = pd.date_range(start='2023-01-01', periods=100, freq='h', tz='UTC')
        main_asset_history = pd.Series(np.linspace(100, 150, 100), index=idx)
        eth_history = pd.Series(np.linspace(280, 200, 100), index=idx) # Strong negative correlation
        sol_history = pd.Series(np.linspace(90, 50, 100), index=idx)   # Strong negative correlation

        mock_get_price_history.side_effect = [main_asset_history, eth_history, sol_history]

        # Test
        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()
        self.assertEqual(signal, -1)

    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_generate_signal_neutral(self, MockConfigManager, mock_get_price_history):
        """Test for a neutral/mixed correlation, expecting a 0 signal."""
        # Setup Mocks
        MockConfigManager.return_value = self.mock_config(['ETHUSDT', 'SOLUSDT'])

        idx = pd.date_range(start='2023-01-01', periods=100, freq='h', tz='UTC')
        main_asset_history = pd.Series(np.linspace(100, 150, 100), index=idx)
        eth_history = pd.Series(np.random.rand(100) * 50 + 200, index=idx) # No correlation
        sol_history = pd.Series(np.linspace(50, 90, 100), index=idx)      # Positive correlation

        mock_get_price_history.side_effect = [main_asset_history, eth_history, sol_history]

        # Test
        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()
        self.assertEqual(signal, 0)

    @patch('src.correlation.analyzer.ConfigManager')
    def test_no_context_assets(self, MockConfigManager):
        """Test that the signal is 0 if no context assets are configured."""
        # Setup Mocks
        MockConfigManager.return_value = self.mock_config([]) # Empty list of assets

        # Test
        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()
        self.assertEqual(signal, 0)

    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_api_error_graceful_handling(self, MockConfigManager, mock_get_price_history):
        """Test that the analyzer handles API errors gracefully and returns 0."""
        # Setup Mocks
        MockConfigManager.return_value = self.mock_config(['ETHUSDT', 'SOLUSDT'])

        idx = pd.date_range(start='2023-01-01', periods=100, freq='h', tz='UTC')
        main_asset_history = pd.Series(np.linspace(100, 150, 100), index=idx)
        # Simulate an API error by returning an empty Series
        eth_history_error = pd.Series([])
        sol_history = pd.Series(np.linspace(50, 90, 100), index=idx)

        mock_get_price_history.side_effect = [main_asset_history, eth_history_error, sol_history]

        # Test
        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()
        # The analyzer should skip the failed asset and calculate based on the successful one.
        # In this case, the single successful correlation is ~1.0, so the signal should be 1.
        self.assertEqual(signal, 1)

        # Test case where ALL context assets fail
        mock_get_price_history.side_effect = [main_asset_history, pd.Series([]), pd.Series([])]
        signal = analyzer.generate_signal()
        self.assertEqual(signal, 0, "Should return 0 if all context assets fail")
