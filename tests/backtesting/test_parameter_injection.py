import unittest
import pandas as pd
from unittest.mock import MagicMock
from src.strategies.confluence import ConfluenceStrategy
from src.data.context import MarketDataContext

class TestConfluenceStrategyParams(unittest.TestCase):
    def setUp(self):
        self.mock_echo = MagicMock()
        self.mock_ecosystem = MagicMock()
        self.weights = {'technical': 1.0}

        # Create dummy primary data
        self.primary_df = pd.DataFrame({'close': [100, 101, 102]}, index=pd.to_datetime(['2023-01-01', '2023-01-02', '2023-01-03']))

    def create_context_with_secondary_rsi(self, rsi_value):
        # Create secondary data
        secondary_df = pd.DataFrame({'close': [100, 101, 102]}, index=pd.to_datetime(['2023-01-01', '2023-01-02', '2023-01-03']))
        # Manually add RSI column (pandas-ta usually adds RSI_14)
        secondary_df['RSI_14'] = rsi_value

        context = MarketDataContext(
            price_df=self.primary_df,
            pair_symbol="BTCUSDT",
            precompute=False, # We manually added RSI
            secondary_df=secondary_df
        )
        return context

    def test_default_thresholds_veto(self):
        """Test that default threshold (70) vetos a LONG if RSI is 75."""
        # RSI 75 > 70 (Default) -> Should return False (Veto)
        context = self.create_context_with_secondary_rsi(75)

        strategy = ConfluenceStrategy(self.weights, self.mock_echo, self.mock_ecosystem)

        # Force check alignment
        # _check_timeframe_alignment is internal, but we can call it for testing
        is_aligned = strategy._check_timeframe_alignment(context, "LONG")
        self.assertFalse(is_aligned, "Should veto LONG when RSI 75 > 70 (default)")

    def test_custom_thresholds_allow(self):
        """Test that custom threshold (80) allows a LONG if RSI is 75."""
        # RSI 75 < 80 (Custom) -> Should return True (Allowed)
        context = self.create_context_with_secondary_rsi(75)

        strategy = ConfluenceStrategy(
            self.weights,
            self.mock_echo,
            self.mock_ecosystem,
            secondary_rsi_overbought=80
        )

        is_aligned = strategy._check_timeframe_alignment(context, "LONG")
        self.assertTrue(is_aligned, "Should allow LONG when RSI 75 < 80 (custom)")

    def test_custom_thresholds_veto_short(self):
        """Test SHORT logic with custom thresholds."""
        # RSI 25 < 30 (Default) -> Veto
        # RSI 25 > 20 (Custom) -> Allow

        context = self.create_context_with_secondary_rsi(25)

        # Case 1: Default (30) -> 25 < 30 -> Veto
        strategy_default = ConfluenceStrategy(self.weights, self.mock_echo, self.mock_ecosystem)
        self.assertFalse(strategy_default._check_timeframe_alignment(context, "SHORT"))

        # Case 2: Custom (20) -> 25 > 20 -> Allow
        strategy_custom = ConfluenceStrategy(
            self.weights,
            self.mock_echo,
            self.mock_ecosystem,
            secondary_rsi_oversold=20
        )
        self.assertTrue(strategy_custom._check_timeframe_alignment(context, "SHORT"))

if __name__ == '__main__':
    unittest.main()
