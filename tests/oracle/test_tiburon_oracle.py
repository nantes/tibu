import unittest
from unittest.mock import MagicMock, patch
import pandas as pd
import json
import sqlite3
from src.oracle.tiburon_oracle import TiburonOracle

class TestTiburonOracle(unittest.TestCase):
    def setUp(self):
        # Mock ConfigManager to avoid loading real config
        self.config_patcher = patch('src.oracle.tiburon_oracle.ConfigManager')
        self.mock_config = self.config_patcher.start()
        self.mock_config_instance = self.mock_config.return_value
        self.mock_config_instance.get_strategy_config.return_value = {"test": "config"}
        self.mock_config_instance.get_trading_mode.return_value = "swing"
        self.mock_config_instance.get_assets_to_analyze.return_value = ["BTC"]

        # Mock LLMAnalyzer
        self.llm_patcher = patch('src.oracle.tiburon_oracle.LLMAnalyzer')
        self.mock_llm_cls = self.llm_patcher.start()
        self.mock_llm_instance = self.mock_llm_cls.return_value

        # Initialize Oracle
        self.oracle = TiburonOracle(db_path=":memory:")

    def tearDown(self):
        self.config_patcher.stop()
        self.llm_patcher.stop()

    @patch('src.oracle.tiburon_oracle.sqlite3.connect')
    @patch('src.oracle.tiburon_oracle.pd.read_sql_query')
    def test_get_recent_trades(self, mock_read_sql, mock_connect):
        # Setup mock data
        mock_df = pd.DataFrame([{
            'timestamp': 1234567890,
            'symbol': 'BTCUSDT',
            'decision': 'LONG',
            'outcome': 'WIN',
            'entry_price': 50000,
            'exit_price': 51000,
            'pnl_percent': 2.0,
            'market_regime': 'Uptrend'
        }])
        mock_read_sql.return_value = mock_df

        # Mock cursor to simulate table existing
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = ("trade_log",)
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value.__enter__.return_value = mock_conn

        trades = self.oracle._get_recent_trades()
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0]['symbol'], 'BTCUSDT')

    @patch('src.oracle.tiburon_oracle.sqlite3.connect')
    @patch('src.oracle.tiburon_oracle.pd.read_sql_query')
    def test_get_performance_summary(self, mock_read_sql, mock_connect):
        # Setup mock data
        mock_df = pd.DataFrame([
            {'outcome': 'WIN', 'pnl_percent': 2.0},
            {'outcome': 'LOSS', 'pnl_percent': -1.0}
        ])
        mock_read_sql.return_value = mock_df

        # Mock cursor
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = ("trade_log",)
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value.__enter__.return_value = mock_conn

        summary = self.oracle._get_performance_summary()
        self.assertEqual(summary['total_trades'], 2)
        self.assertEqual(summary['win_rate'], 50.0)
        self.assertEqual(summary['total_pnl_percent'], 1.0)

    @patch('src.oracle.tiburon_oracle.sqlite3.connect')
    @patch('src.oracle.tiburon_oracle.pd.read_sql_query')
    def test_get_recent_llm_logs(self, mock_read_sql, mock_connect):
        # Setup mock data
        mock_df = pd.DataFrame([{
            'timestamp': 1234567890,
            'provider': 'ollama',
            'model': 'llama3',
            'role': 'risk_analyst',
            'output': 'Risk high.'
        }])
        mock_read_sql.return_value = mock_df

        # Mock cursor
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = ("llm_analysis_logs",)
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value.__enter__.return_value = mock_conn

        logs = self.oracle._get_recent_llm_logs()
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]['role'], 'risk_analyst')

    def test_ask(self):
        # Mock LLM response
        expected_answer = "The last trade was a WIN."
        self.mock_llm_instance._call_llm.return_value = {"answer": expected_answer}

        # Mock internal data fetchers to return empty/defaults so we don't need to mock DB here
        self.oracle._get_recent_trades = MagicMock(return_value=[])
        self.oracle._get_market_snapshot = MagicMock(return_value={})
        self.oracle._get_performance_summary = MagicMock(return_value={})
        self.oracle._get_recent_llm_logs = MagicMock(return_value=[])

        answer = self.oracle.ask("What was the last trade?")

        self.assertEqual(answer, expected_answer)

        # Verify call args
        args, _ = self.mock_llm_instance._call_llm.call_args
        prompt = args[0]
        self.assertIn("SYSTEM CONTEXT", prompt)
        self.assertIn("What was the last trade?", prompt)
        self.assertIn("RESPONSE FORMAT", prompt)
