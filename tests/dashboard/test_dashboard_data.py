import unittest
from unittest.mock import MagicMock, patch
import pandas as pd
from src.dashboard.data import get_llm_performance_metrics

class TestDashboardData(unittest.TestCase):
    @patch('src.dashboard.data.get_connection')
    def test_get_llm_performance_metrics(self, mock_get_connection):
        # Mock database connection and query result
        mock_conn = MagicMock()
        mock_get_connection.return_value.__enter__.return_value = mock_conn

        # Create a mock DataFrame simulating joined trade and llm logs
        data = {
            'role': ['risk_analyst', 'risk_analyst', 'growth_analyst'],
            'provider': ['ollama', 'ollama', 'openai'],
            'model': ['llama3', 'llama3', 'gpt-4'],
            'outcome': ['WIN', 'LOSS', 'WIN'],
            'entry_price': [100, 100, 200],
            'pnl_percent': [0.05, -0.02, 0.10],
            'timestamp': ['2024-01-01 10:00:00', '2024-01-02 10:00:00', '2024-01-03 10:00:00']
        }
        df_mock = pd.DataFrame(data)

        # Patch read_sql_query to return our mock dataframe
        with patch('pandas.read_sql_query', return_value=df_mock):
            result = get_llm_performance_metrics()

        # Assertions
        self.assertFalse(result.empty)
        self.assertIn('role', result.columns)
        self.assertIn('win_rate', result.columns)
        self.assertIn('max_drawdown', result.columns)
        self.assertIn('score', result.columns)

        # Check calculations for risk_analyst/ollama/llama3
        # 1 Win, 1 Loss. Win Rate = 50%
        risk_row = result[result['role'] == 'risk_analyst'].iloc[0]
        self.assertEqual(risk_row['total_trades'], 2)
        self.assertEqual(risk_row['win_rate'], 50.0)

        # Drawdown calculation check
        # Trade 1: +5% -> Eq 1.05. Peak 1.05. DD 0.
        # Trade 2: -2% -> Eq 1.05 * 0.98 = 1.029. Peak 1.05. DD = (1.029 - 1.05)/1.05 = -0.02
        # So Max Drawdown should be close to -2%
        self.assertAlmostEqual(risk_row['max_drawdown'], -2.0, delta=0.1)

    @patch('src.dashboard.data.get_connection')
    def test_get_llm_performance_metrics_empty(self, mock_get_connection):
        mock_conn = MagicMock()
        mock_get_connection.return_value.__enter__.return_value = mock_conn

        with patch('pandas.read_sql_query', return_value=pd.DataFrame()):
            result = get_llm_performance_metrics()

        self.assertTrue(result.empty)

if __name__ == '__main__':
    unittest.main()
