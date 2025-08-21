import unittest
import pandas as pd
import numpy as np
from unittest.mock import patch
from src.analysis import AnalysisEngine

# This is a complex way to test, but necessary because the function under test
# recalculates indicators internally. We need to mock the indicator calculation
# itself to test the confluence logic.

class TestAnalysisEngineTechnicalSignal(unittest.TestCase):

    def setUp(self):
        """Set up a base engine and dataframe for all technical signal tests."""
        self.engine = AnalysisEngine(weights={}, confluence_threshold=0.7)
        # The content of this dataframe doesn't matter as much, since we will
        # be mocking the indicator calculations. It just needs to have 50+ rows.
        self.price_df = pd.DataFrame({'Close': np.zeros(60)})

    @patch('pandas.core.frame.DataFrame.ta')
    def test_technical_signal_buy_confluence(self, mock_ta):
        """Test BUY signal with 2/3 indicators agreeing."""
        # 1. Prepare the input DataFrame for the test
        test_df = self.price_df.copy()
        # Add columns for the indicators that the function expects
        test_df['SMA_50'] = 0
        test_df['RSI_14'] = 0
        test_df['BBL_20_2.0'] = 0
        test_df['BBU_20_2.0'] = 0

        # 2. Manually set the final row to create the test scenario
        test_df.iloc[-1, test_df.columns.get_loc('Close')] = 101
        test_df.iloc[-1, test_df.columns.get_loc('SMA_50')] = 100   # BUY
        test_df.iloc[-1, test_df.columns.get_loc('RSI_14')] = 29    # BUY
        test_df.iloc[-1, test_df.columns.get_loc('BBL_20_2.0')] = 102 # Neutral
        test_df.iloc[-1, test_df.columns.get_loc('BBU_20_2.0')] = 105

        # 3. Configure the mock to do nothing, so our manual values are used
        mock_ta.sma.return_value = None
        mock_ta.rsi.return_value = None
        mock_ta.bbands.return_value = None

        # 4. Call the function and assert
        self.assertEqual(self.engine.get_technical_signal(test_df), 1)

    @patch('pandas.core.frame.DataFrame.ta')
    def test_technical_signal_sell_confluence(self, mock_ta):
        """Test SELL signal with 2/3 indicators agreeing."""
        test_df = self.price_df.copy()
        test_df['SMA_50'] = 0
        test_df['RSI_14'] = 0
        test_df['BBL_20_2.0'] = 0
        test_df['BBU_20_2.0'] = 0

        test_df.iloc[-1, test_df.columns.get_loc('Close')] = 99
        test_df.iloc[-1, test_df.columns.get_loc('SMA_50')] = 100   # SELL
        test_df.iloc[-1, test_df.columns.get_loc('RSI_14')] = 71    # SELL
        test_df.iloc[-1, test_df.columns.get_loc('BBL_20_2.0')] = 98 # Neutral
        test_df.iloc[-1, test_df.columns.get_loc('BBU_20_2.0')] = 102

        mock_ta.sma.return_value = None
        mock_ta.rsi.return_value = None
        mock_ta.bbands.return_value = None

        self.assertEqual(self.engine.get_technical_signal(test_df), -1)

    @patch('pandas.core.frame.DataFrame.ta')
    def test_technical_signal_neutral_one_signal(self, mock_ta):
        """Test NEUTRAL signal with only 1/3 indicators agreeing."""
        test_df = self.price_df.copy()
        test_df['SMA_50'] = 0
        test_df['RSI_14'] = 0
        test_df['BBL_20_2.0'] = 0
        test_df['BBU_20_2.0'] = 0

        test_df.iloc[-1, test_df.columns.get_loc('Close')] = 101
        test_df.iloc[-1, test_df.columns.get_loc('SMA_50')] = 100   # BUY
        test_df.iloc[-1, test_df.columns.get_loc('RSI_14')] = 50    # Neutral
        test_df.iloc[-1, test_df.columns.get_loc('BBL_20_2.0')] = 98 # Neutral
        test_df.iloc[-1, test_df.columns.get_loc('BBU_20_2.0')] = 102

        mock_ta.sma.return_value = None
        mock_ta.rsi.return_value = None
        mock_ta.bbands.return_value = None

        self.assertEqual(self.engine.get_technical_signal(test_df), 0)

    def test_technical_signal_insufficient_data(self):
        """Test NEUTRAL signal for insufficient data, no mocks needed."""
        insufficient_df = self.price_df.head(40)
        self.assertEqual(self.engine.get_technical_signal(insufficient_df), 0)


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
