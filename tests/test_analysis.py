import unittest
import pandas as pd
import numpy as np
from unittest.mock import patch
from src.analysis import AnalysisEngine
from src.data.context import MarketDataContext

class TestAnalysisEngineTechnicalSignal(unittest.TestCase):

    def setUp(self):
        """Set up a base engine and dataframe for all technical signal tests."""
        self.engine = AnalysisEngine(weights={}, confluence_threshold=0.7)
        self.base_df = pd.DataFrame({
            'close': np.full(60, 100.0),
            'high': np.full(60, 105.0),
            'low': np.full(60, 95.0),
            'open': np.full(60, 100.0),
            'volume': np.full(60, 1000.0)
        })

    @patch('src.data.context.MarketDataContext.precompute_indicators')
    def test_technical_signal_buy_confluence(self, mock_precompute):
        """Test BUY signal with 2/3 indicators agreeing."""
        test_df = self.base_df.copy()
        # Manually set the indicator values on the final row
        test_df.loc[test_df.index[-1], 'SMA_50'] = 90  # Price > SMA
        test_df.loc[test_df.index[-1], 'RSI_14'] = 29  # RSI < 30 (Oversold)
        test_df.loc[test_df.index[-1], 'BBL_20_2.0'] = 98
        test_df.loc[test_df.index[-1], 'BBU_20_2.0'] = 102

        context = MarketDataContext(test_df)
        self.assertEqual(self.engine.get_technical_signal(context), 1)

    @patch('src.data.context.MarketDataContext.precompute_indicators')
    def test_technical_signal_sell_confluence(self, mock_precompute):
        """Test SELL signal with 2/3 indicators agreeing."""
        test_df = self.base_df.copy()
        test_df.loc[test_df.index[-1], 'SMA_50'] = 110 # Price < SMA
        test_df.loc[test_df.index[-1], 'RSI_14'] = 71  # RSI > 70 (Overbought)
        test_df.loc[test_df.index[-1], 'BBL_20_2.0'] = 98
        test_df.loc[test_df.index[-1], 'BBU_20_2.0'] = 102

        context = MarketDataContext(test_df)
        self.assertEqual(self.engine.get_technical_signal(context), -1)

    @patch('src.data.context.MarketDataContext.precompute_indicators')
    def test_technical_signal_neutral_one_signal(self, mock_precompute):
        """Test NEUTRAL signal with only 1/3 indicators agreeing."""
        test_df = self.base_df.copy()
        test_df.loc[test_df.index[-1], 'SMA_50'] = 90  # Price > SMA (Buy)
        test_df.loc[test_df.index[-1], 'RSI_14'] = 50  # Neutral
        test_df.loc[test_df.index[-1], 'BBL_20_2.0'] = 98
        test_df.loc[test_df.index[-1], 'BBU_20_2.0'] = 102

        context = MarketDataContext(test_df)
        self.assertEqual(self.engine.get_technical_signal(context), 0)

    @patch('src.data.context.MarketDataContext.precompute_indicators')
    def test_technical_signal_insufficient_data(self, mock_precompute):
        """Test NEUTRAL signal for insufficient data."""
        insufficient_df = self.base_df.head(40)
        context = MarketDataContext(insufficient_df)
        self.assertEqual(self.engine.get_technical_signal(context), 0)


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
        market_data = {'technical': 1, 'sentiment': 1, 'narrative': 1, 'derivatives': 1, 'microstructure': 0}
        self.assertEqual(self.engine.analyze(market_data), 'LONG')

    def test_analyze_short_signal(self):
        market_data = {'technical': -1, 'sentiment': -1, 'narrative': 0, 'derivatives': -1, 'microstructure': -1}
        self.assertEqual(self.engine.analyze(market_data), 'SHORT')

    def test_analyze_neutral_signal(self):
        market_data = {'technical': 1, 'sentiment': -1, 'narrative': 0, 'derivatives': 0, 'microstructure': 1}
        self.assertEqual(self.engine.analyze(market_data), 'NEUTRAL')


if __name__ == '__main__':
    unittest.main()
