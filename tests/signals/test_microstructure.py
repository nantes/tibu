import unittest
from unittest.mock import MagicMock, patch
from src.signals.microstructure import get_microstructure_signal
from src.microstructure.analyzer import LiquidityAnalyzer

class TestMicrostructureSignal(unittest.TestCase):
    def setUp(self):
        self.mock_context = MagicMock()
        self.mock_context.get_current_price.return_value = 50000.0
        self.mock_context.get_pair_symbol.return_value = "BTC/USDT"

        # Mock the analyzer instance
        self.mock_analyzer = MagicMock(spec=LiquidityAnalyzer)

    @patch('src.signals.microstructure.get_order_book_depth')
    def test_get_microstructure_signal_calls_both_methods(self, mock_get_order_book):
        """Test that the signal generator calls both liquidity walls and order flow analysis."""
        # Setup mocks
        mock_order_book = {'bids': [[49000, 1.0]], 'asks': [[51000, 1.0]]}
        mock_get_order_book.return_value = mock_order_book

        self.mock_analyzer.analyze_liquidity_walls.return_value = 1
        self.mock_analyzer.analyze_order_flow.return_value = 1

        # Execute
        # Note: We are testing the FUTURE signature here, passing the analyzer instance
        signal = get_microstructure_signal(self.mock_context, self.mock_analyzer)

        # Assert calls
        self.mock_analyzer.analyze_liquidity_walls.assert_called_once_with(mock_order_book, 50000.0)
        self.mock_analyzer.analyze_order_flow.assert_called_once_with(mock_order_book, 50000.0)

        # Assert result (1 + 1 clamped to 1)
        self.assertEqual(signal, 1)

    @patch('src.signals.microstructure.get_order_book_depth')
    def test_signal_clamping(self, mock_get_order_book):
        """Test that the combined signal is clamped to [-1, 1]."""
        # Provide dummy data so the check passes
        mock_order_book = {'bids': [[50000, 1]], 'asks': [[51000, 1]]}
        mock_get_order_book.return_value = mock_order_book

        # Case 1: Both bullish -> 2 -> 1
        self.mock_analyzer.analyze_liquidity_walls.return_value = 1
        self.mock_analyzer.analyze_order_flow.return_value = 1
        self.assertEqual(get_microstructure_signal(self.mock_context, self.mock_analyzer), 1)

        # Case 2: Both bearish -> -2 -> -1
        self.mock_analyzer.analyze_liquidity_walls.return_value = -1
        self.mock_analyzer.analyze_order_flow.return_value = -1
        self.assertEqual(get_microstructure_signal(self.mock_context, self.mock_analyzer), -1)

    @patch('src.signals.microstructure.get_order_book_depth')
    def test_signal_conflict_resolution(self, mock_get_order_book):
        """Test that conflicting signals cancel out."""
        # Provide dummy data so the check passes
        mock_order_book = {'bids': [[50000, 1]], 'asks': [[51000, 1]]}
        mock_get_order_book.return_value = mock_order_book

        # Wall says BUY, Flow says SELL -> 0
        self.mock_analyzer.analyze_liquidity_walls.return_value = 1
        self.mock_analyzer.analyze_order_flow.return_value = -1
        self.assertEqual(get_microstructure_signal(self.mock_context, self.mock_analyzer), 0)

    @patch('src.signals.microstructure.get_order_book_depth')
    def test_missing_data_returns_zero(self, mock_get_order_book):
        """Test that missing price or symbol returns 0 and skips analysis."""
        self.mock_context.get_current_price.return_value = None

        signal = get_microstructure_signal(self.mock_context, self.mock_analyzer)

        self.assertEqual(signal, 0)
        self.mock_analyzer.analyze_liquidity_walls.assert_not_called()

if __name__ == '__main__':
    unittest.main()
