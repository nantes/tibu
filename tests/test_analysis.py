import unittest
import pandas as pd
import numpy as np
from unittest.mock import patch, MagicMock
from src.analysis import AnalysisEngine
from src.data.context import MarketDataContext

class TestAnalysisEngineTechnicalSignal(unittest.TestCase):

    def setUp(self):
        """Set up a base engine and dataframe for all technical signal tests."""
        self.engine = AnalysisEngine(weights={}, confluence_threshold=0.7)
        # The dataframe needs uppercase columns now to match the rest of the app
        self.base_df = pd.DataFrame({
            'Close': np.full(60, 100.0),
            'High': np.full(60, 105.0),
            'Low': np.full(60, 95.0),
            'Open': np.full(60, 100.0),
            'Volume': np.full(60, 1000.0)
        })
        self.default_params = {
            'rsi_len': 14, 'sma_len': 50, 'bband_len': 20, 'confluence_n_signals': 2
        }

    @patch('src.signals.technical.ta')
    def test_technical_signal_buy_confluence(self, mock_ta):
        """Test BUY signal with mocked indicator values."""
        # Configure mock return values for pandas-ta functions
        mock_ta.sma.return_value = pd.Series([90]) # Price > SMA
        mock_ta.rsi.return_value = pd.Series([29]) # RSI < 30 (Oversold)
        mock_bbands = pd.DataFrame({
            'BBL_20_2.0': [98],
            'BBU_20_2.0': [102]
        })
        mock_ta.bbands.return_value = mock_bbands

        context = MarketDataContext(self.base_df)
        # Pass params dictionary to the call
        self.assertEqual(self.engine.get_technical_signal(context, self.default_params), 1)

    @patch('src.signals.technical.ta')
    def test_technical_signal_sell_confluence(self, mock_ta):
        """Test SELL signal with mocked indicator values."""
        mock_ta.sma.return_value = pd.Series([110]) # Price < SMA
        mock_ta.rsi.return_value = pd.Series([71])  # RSI > 70 (Overbought)
        mock_bbands = pd.DataFrame({
            'BBL_20_2.0': [98],
            'BBU_20_2.0': [102]
        })
        mock_ta.bbands.return_value = mock_bbands

        context = MarketDataContext(self.base_df)
        self.assertEqual(self.engine.get_technical_signal(context, self.default_params), -1)

    @patch('src.signals.technical.ta')
    def test_technical_signal_neutral_one_signal(self, mock_ta):
        """Test NEUTRAL signal with only 1/3 indicators agreeing."""
        mock_ta.sma.return_value = pd.Series([90]) # Price > SMA (Buy)
        mock_ta.rsi.return_value = pd.Series([50])  # Neutral
        mock_bbands = pd.DataFrame({
            'BBL_20_2.0': [98],
            'BBU_20_2.0': [102]
        })
        mock_ta.bbands.return_value = mock_bbands

        context = MarketDataContext(self.base_df)
        self.assertEqual(self.engine.get_technical_signal(context, self.default_params), 0)

    def test_technical_signal_insufficient_data(self):
        """Test NEUTRAL signal for insufficient data."""
        # This test no longer needs a mock because the function now checks data length
        insufficient_df = self.base_df.head(40)
        context = MarketDataContext(insufficient_df)
        # Use params that require more data than available
        long_params = {'sma_len': 50, 'bband_len': 20, 'rsi_len': 14, 'confluence_n_signals': 2}
        self.assertEqual(self.engine.get_technical_signal(context, long_params), 0)


class TestAnalysisEngineIntegration(unittest.TestCase):
    # The original tests for the analyze method are kept here, separate
    # from the complex unit tests for the technical signal.
    def setUp(self):
        self.test_weights = {
            "technical": 1.5, "sentiment": 1.2, "narrative": 1.0,
            "derivatives": 1.3, "microstructure": 0.8
        }
        self.engine = AnalysisEngine(weights=self.test_weights, confluence_threshold=0.7)

    def test_analyze_long_signal(self):
        market_data = {'technical': 1, 'sentiment': {'signal': 1, 'frenzy_mode_active': False}, 'narrative': 1, 'derivatives': 1, 'microstructure': 0}
        self.assertEqual(self.engine.analyze(market_data), 'LONG')

    def test_analyze_short_signal(self):
        market_data = {'technical': -1, 'sentiment': {'signal': -1, 'frenzy_mode_active': False}, 'narrative': 0, 'derivatives': -1, 'microstructure': -1}
        self.assertEqual(self.engine.analyze(market_data), 'SHORT')

    def test_analyze_neutral_signal(self):
        market_data = {'technical': 1, 'sentiment': {'signal': -1, 'frenzy_mode_active': False}, 'narrative': 0, 'derivatives': 0, 'microstructure': 1}
        self.assertEqual(self.engine.analyze(market_data), 'NEUTRAL')


if __name__ == '__main__':
    unittest.main()
