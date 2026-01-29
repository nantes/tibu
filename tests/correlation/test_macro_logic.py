import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np

from src.correlation.analyzer import EcosystemAnalyzer

class TestMacroLogic(unittest.TestCase):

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

    @patch('src.correlation.analyzer.get_macro_history')
    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_spx_positive_correlation(self, MockConfigManager, mock_get_price_history, mock_get_macro_history):
        """
        Test that SPX (S&P 500) positive correlation contributes positively.
        Expected Signal: 1 (Strong Correlation)
        """
        MockConfigManager.return_value = self.mock_config(['^GSPC'])

        # Create identical series for strong positive correlation with alignment
        idx = pd.date_range(start='2023-01-01', periods=100, freq='D', tz='UTC')
        prices = pd.Series(np.linspace(100, 200, 100), index=idx)

        # mock_get_price_history returns main asset data
        mock_get_price_history.return_value = prices

        # mock_get_macro_history returns SPX data
        spx_series = prices.copy()
        mock_get_macro_history.return_value = spx_series

        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()

        # Correlation should be 1.0. Signal should be 1.
        self.assertEqual(signal, 1)
        mock_get_macro_history.assert_called_with('^GSPC', period='1mo', interval='1h')

    @patch('src.correlation.analyzer.get_macro_history')
    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_dxy_inversion_logic_bullish(self, MockConfigManager, mock_get_price_history, mock_get_macro_history):
        """
        Test that DXY (Dollar Index) NEGATIVE correlation results in POSITIVE contribution (Bullish).
        Normal market behavior: DXY Down -> Crypto Up (Negative Correlation).
        Logic: Invert correlation. -(-0.9) = +0.9.
        Expected Signal: 1.
        """
        MockConfigManager.return_value = self.mock_config(['DX-Y.NYB'])

        idx = pd.date_range(start='2023-01-01', periods=100, freq='D', tz='UTC')
        # Main asset goes UP
        prices = pd.Series(np.linspace(100, 200, 100), index=idx)
        mock_get_price_history.return_value = prices

        # DXY goes DOWN (Strong Negative Correlation)
        dxy_series = pd.Series(np.linspace(200, 100, 100), index=idx) # Perfect inverse
        mock_get_macro_history.return_value = dxy_series

        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()

        # Raw Correlation is -1.0.
        # Inverted Correlation is +1.0.
        # Signal should be 1.
        self.assertEqual(signal, 1)

    @patch('src.correlation.analyzer.get_macro_history')
    @patch('src.correlation.analyzer.get_price_history')
    @patch('src.correlation.analyzer.ConfigManager')
    def test_dxy_inversion_logic_bearish(self, MockConfigManager, mock_get_price_history, mock_get_macro_history):
        """
        Test that DXY (Dollar Index) POSITIVE correlation results in NEGATIVE contribution (Bearish/Risk Off).
        Anomalous behavior: DXY Up -> Crypto Up (Positive Correlation).
        Logic: Invert correlation. -(+0.9) = -0.9.
        Expected Signal: -1 (Divergence/Risk).
        """
        MockConfigManager.return_value = self.mock_config(['DX-Y.NYB'])

        idx = pd.date_range(start='2023-01-01', periods=100, freq='D', tz='UTC')
        # Main asset goes UP
        prices = pd.Series(np.linspace(100, 200, 100), index=idx)
        mock_get_price_history.return_value = prices

        # DXY goes UP (Strong Positive Correlation)
        dxy_series = pd.Series(np.linspace(100, 200, 100), index=idx)
        mock_get_macro_history.return_value = dxy_series

        analyzer = EcosystemAnalyzer()
        signal = analyzer.generate_signal()

        # Raw Correlation is +1.0.
        # Inverted Correlation is -1.0.
        # Signal should be -1.
        self.assertEqual(signal, -1)
