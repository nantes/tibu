import unittest
import pandas as pd
from io import StringIO
from src.trade_recorder.performance_analyzer import analyze_performance

class TestPerformanceAnalyzer(unittest.TestCase):

    def test_analyze_performance_with_data(self):
        """Test performance analysis with a sample trade log."""
        # Create a sample CSV in-memory with the new header
        csv_data = """timestamp,decision,outcome,entry_price,quantity,narrative,technical,sentiment,derivatives,microstructure
2023-01-01,EXECUTE_LONG,WIN,10000,0.01,1,1,0,1,0
2023-01-02,EXECUTE_SHORT,LOSS,11000,0.01,0,-1,-1,-1,0
2023-01-03,EXECUTE_LONG,WIN,10500,0.01,1,1,1,0,0
2023-01-04,EXECUTE_LONG,LOSS,10600,0.01,0,1,0,0,0
"""
        csv_file = StringIO(csv_data)

        metrics = analyze_performance(filepath=csv_file)

        self.assertEqual(metrics['total_trades'], 4)
        self.assertEqual(metrics['win_rate'], 50.0)

        layers = metrics['win_rate_by_layer']

        # Narrative: 2 trades (1, 1), 2 wins -> 100% win rate
        self.assertEqual(layers['narrative']['trades'], 2)
        self.assertEqual(layers['narrative']['win_rate'], 100.0)

        # Technical: 4 trades (1, -1, 1, 1), 2 wins -> 50% win rate
        self.assertEqual(layers['technical']['trades'], 4)
        self.assertEqual(layers['technical']['win_rate'], 50.0)

    def test_analyze_performance_no_file(self):
        """Test behavior when the log file does not exist."""
        metrics = analyze_performance(filepath="non_existent_file.csv")
        self.assertEqual(metrics['total_trades'], 0)

    def test_analyze_performance_empty_file(self):
        """Test behavior with an empty trade log."""
        csv_file = StringIO("timestamp,decision,outcome,entry_price,quantity,narrative,technical,sentiment,derivatives,microstructure\n")
        metrics = analyze_performance(filepath=csv_file)
        self.assertEqual(metrics['total_trades'], 0)

if __name__ == '__main__':
    unittest.main()
