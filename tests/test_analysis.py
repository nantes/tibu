import unittest
import pandas as pd
import numpy as np
from unittest.mock import patch, MagicMock

from src.analysis import AnalysisEngine
from src.signals.echo import EchoAnalyzer
from src.data.context import MarketDataContext
from src.strategies.base import BaseStrategy
from src.strategies.confluence import ConfluenceStrategy
from src.correlation.analyzer import EcosystemAnalyzer

class TestAnalysisEngineTechnicalSignal(unittest.TestCase):

    def setUp(self):
        """Set up a base engine and dataframe for all technical signal tests."""
        # The engine requires a strategy, so we provide a mock one.
        mock_strategy = MagicMock(spec=BaseStrategy)
        self.engine = AnalysisEngine(strategy=mock_strategy)

        # The dataframe needs the specific "*PriceUsd" columns to match the backtest data format
        self.base_df = pd.DataFrame({
            'closePriceUsd': np.full(60, 100.0),
            'highPriceUsd': np.full(60, 105.0),
            'lowPriceUsd': np.full(60, 95.0),
            'openPriceUsd': np.full(60, 100.0),
            'volume': np.full(60, 1000.0)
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

        # Bolt: Usamos precompute=False para forzar el uso de los mocks en lugar de los indicadores reales
        context = MarketDataContext(self.base_df, pair_symbol='BTC/USD', precompute=False)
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

        # Bolt: Usamos precompute=False para forzar el uso de los mocks
        context = MarketDataContext(self.base_df, pair_symbol='BTC/USD', precompute=False)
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

        # Bolt: Usamos precompute=False para forzar el uso de los mocks
        context = MarketDataContext(self.base_df, pair_symbol='BTC/USD', precompute=False)
        self.assertEqual(self.engine.get_technical_signal(context, self.default_params), 0)

    def test_technical_signal_insufficient_data(self):
        """Test NEUTRAL signal for insufficient data."""
        # This test no longer needs a mock because the function now checks data length
        insufficient_df = self.base_df.head(40)
        context = MarketDataContext(insufficient_df, pair_symbol='BTC/USD')
        # Use params that require more data than available
        long_params = {'sma_len': 50, 'bband_len': 20, 'rsi_len': 14, 'confluence_n_signals': 2}
        self.assertEqual(self.engine.get_technical_signal(context, long_params), 0)


class TestConfluenceStrategy(unittest.TestCase):
    """
    Tests for the ConfluenceStrategy, which contains the main decision logic
    previously in AnalysisEngine.
    """
    def setUp(self):
        self.test_weights = {
            "technical": 1.5, "sentiment": 1.2, "derivatives": 1.3, "echo": 1.0, "onchain": 1.0, "volatility": 1.0, "ecosystem": 1.0
        }
        mock_echo_analyzer = MagicMock(spec=EchoAnalyzer)
        mock_echo_analyzer.generate_signal.return_value = 0 # Neutral echo

        mock_ecosystem_analyzer = MagicMock(spec=EcosystemAnalyzer)
        mock_ecosystem_analyzer.generate_signal.return_value = 0 # Neutral ecosystem
        # We now test the strategy directly
        self.strategy = ConfluenceStrategy(
            weights=self.test_weights,
            echo_analyzer=mock_echo_analyzer,
            ecosystem_analyzer=mock_ecosystem_analyzer
        )

    def test_analyze_long_signal(self):
        market_data = {'technical': 1, 'sentiment': {'signal': 1, 'frenzy_mode_active': False}, 'derivatives': 1, 'onchain': 1}
        self.assertEqual(self.strategy.analyze(market_data), 'LONG')

    def test_analyze_short_signal(self):
        market_data = {'technical': -1, 'sentiment': {'signal': -1, 'frenzy_mode_active': False}, 'derivatives': -1, 'onchain': -1}
        self.assertEqual(self.strategy.analyze(market_data), 'SHORT')

    def test_analyze_neutral_signal(self):
        market_data = {'technical': 1, 'sentiment': {'signal': -1, 'frenzy_mode_active': False}, 'derivatives': 0, 'onchain': 1}
        self.assertEqual(self.strategy.analyze(market_data), 'NEUTRAL')


if __name__ == '__main__':
    unittest.main()
