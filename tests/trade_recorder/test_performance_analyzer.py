import unittest
import pandas as pd
from io import StringIO
from src.trade_recorder.performance_analyzer import analyze_performance

class TestPerformanceAnalyzer(unittest.TestCase):

    def test_analyze_performance_with_data(self):
        """Test performance analysis with a sample trade log."""
        # Create a sample CSV in-memory
        csv_data = """timestamp,decision,outcome,entry_price,quantity,signal_narrative,signal_technical,signal_sentiment,signal_derivatives,signal_microstructure
2023-01-01,EXECUTE_LONG,WIN,10000,0.01,BUY,BUY,NEUTRAL,BUY,NEUTRAL
2023-01-02,EXECUTE_SHORT,LOSS,11000,0.01,NEUTRAL,SELL,SELL,SELL,NEUTRAL
2023-01-03,EXECUTE_LONG,WIN,10500,0.01,BUY,BUY,BUY,NEUTRAL,NEUTRAL
2023-01-04,EXECUTE_LONG,LOSS,10600,0.01,NEUTRAL,BUY,NEUTRAL,NEUTRAL,NEUTRAL
"""
        # Use StringIO to treat the string as a file
        csv_file = StringIO(csv_data)

        metrics = analyze_performance(filepath=csv_file)

        # Overall assertions
        self.assertEqual(metrics['total_trades'], 4)
        self.assertEqual(metrics['win_rate'], 50.0) # 2 wins out of 4 trades

        # Layer-specific assertions
        layers = metrics['win_rate_by_layer']

        # Narrative: 2 trades (BUY, BUY), 2 wins -> 100% win rate
        self.assertEqual(layers['signal_narrative']['trades'], 2)
        self.assertEqual(layers['signal_narrative']['win_rate'], 100.0)

        # Technical: 4 trades (BUY, SELL, BUY, BUY), 2 wins -> 50% win rate
        self.assertEqual(layers['signal_technical']['trades'], 4)
        self.assertEqual(layers['signal_technical']['win_rate'], 50.0)

        # Sentiment: 2 trades (SELL, BUY), 1 win -> 50% win rate
        self.assertEqual(layers['signal_sentiment']['trades'], 2)
        self.assertEqual(layers['signal_sentiment']['win_rate'], 50.0)

        # Derivatives: 2 trades (BUY, SELL), 1 win -> 50% win rate
        self.assertEqual(layers['signal_derivatives']['trades'], 2)
        self.assertEqual(layers['signal_derivatives']['win_rate'], 50.0)

        # Microstructure: 0 trades -> 0% win rate
        self.assertEqual(layers['signal_microstructure']['trades'], 0)
        self.assertEqual(layers['signal_microstructure']['win_rate'], 0)

    def test_analyze_performance_no_file(self):
        """Test behavior when the log file does not exist."""
        metrics = analyze_performance(filepath="non_existent_file.csv")
        self.assertEqual(metrics['total_trades'], 0)
        self.assertEqual(metrics['win_rate'], 0)

    def test_analyze_performance_empty_file(self):
        """Test behavior with an empty trade log."""
        csv_file = StringIO("timestamp,decision,outcome,signal_narrative,signal_technical,signal_sentiment,signal_derivatives,signal_microstructure\n")
        metrics = analyze_performance(filepath=csv_file)
        self.assertEqual(metrics['total_trades'], 0)
        self.assertEqual(metrics['win_rate'], 0)

if __name__ == '__main__':
    unittest.main()
