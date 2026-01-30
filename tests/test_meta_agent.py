import unittest
import sqlite3
import pandas as pd
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from src.learning.meta_agent import MetaAgent
from src.config.manager import ConfigManager
import json

class TestMetaAgent(unittest.TestCase):
    def setUp(self):
        # Create an in-memory database
        self.conn = sqlite3.connect(":memory:")
        self.cursor = self.conn.cursor()

        # Setup tables
        self.cursor.execute("""
            CREATE TABLE trade_log (
                trade_id INTEGER PRIMARY KEY,
                session_id TEXT,
                outcome TEXT,
                timestamp TEXT,
                entry_price REAL
            )
        """)
        self.cursor.execute("""
            CREATE TABLE llm_analysis_logs (
                session_id TEXT,
                role TEXT,
                provider TEXT,
                model TEXT
            )
        """)

        # Insert Mock Data
        # Scenario:
        # Model A (Ollama/Llama3) has 5 trades, 1 WIN (WR 20%)
        # Model B (OpenAI/GPT-4o) has 5 trades, 4 WINS (WR 80%)

        now_str = datetime.now(timezone.utc).isoformat()

        # Model A Data
        for i in range(5):
            sid = f"session_a_{i}"
            outcome = "WIN" if i == 0 else "LOSS"
            self.cursor.execute("INSERT INTO trade_log (session_id, outcome, timestamp) VALUES (?, ?, ?)",
                                (sid, outcome, now_str))
            self.cursor.execute("INSERT INTO llm_analysis_logs (session_id, role, provider, model) VALUES (?, ?, ?, ?)",
                                (sid, "risk_analyst", "ollama", "llama3"))

        # Model B Data
        for i in range(5):
            sid = f"session_b_{i}"
            outcome = "WIN" if i < 4 else "LOSS" # 4 Wins
            self.cursor.execute("INSERT INTO trade_log (session_id, outcome, timestamp) VALUES (?, ?, ?)",
                                (sid, outcome, now_str))
            self.cursor.execute("INSERT INTO llm_analysis_logs (session_id, role, provider, model) VALUES (?, ?, ?, ?)",
                                (sid, "risk_analyst", "openai", "gpt-4o"))

        self.conn.commit()

        # Mock ConfigManager
        self.mock_config_manager = MagicMock(spec=ConfigManager)
        self.mock_config_manager.get_database_path.return_value = ":memory:" # This won't work directly because MetaAgent opens its own connection
        # Instead of path, we need to trick sqlite3.connect or use a file-based db for tests or patch sqlite3.connect

        self.mock_config_manager.get_llm_config.return_value = {
            "provider": "ollama",
            "model": "llama3",
            "agent_roles": {
                "risk_analyst": {"provider": "ollama", "model": "llama3"} # Current is Model A (Bad)
            }
        }

    def tearDown(self):
        self.conn.close()

    @patch('src.learning.meta_agent.sqlite3.connect')
    def test_evaluate_performance(self, mock_connect):
        # We assume the MetaAgent connects to the DB path.
        # Since we use :memory: in setUp, other connections won't see it unless we share the connection object.
        # But sqlite3.connect(":memory:") creates a NEW db every time.
        # So we must mock sqlite3.connect to return OUR connection object (or a mock that behaves like it).

        # However, context manager support is needed: with sqlite3.connect(...)
        mock_connect.return_value.__enter__.return_value = self.conn

        agent = MetaAgent(config_manager=self.mock_config_manager)

        df = agent.evaluate_performance(lookback_days=100)

        # Verify columns
        self.assertIn("role", df.columns)
        self.assertIn("win_rate", df.columns)

        # Verify Results
        # Model A (llama3)
        row_a = df[df['model'] == 'llama3'].iloc[0]
        self.assertEqual(row_a['total_trades'], 5)
        self.assertEqual(row_a['wins'], 1)
        self.assertEqual(row_a['win_rate'], 0.2)

        # Model B (gpt-4o)
        row_b = df[df['model'] == 'gpt-4o'].iloc[0]
        self.assertEqual(row_b['total_trades'], 5)
        self.assertEqual(row_b['wins'], 4)
        self.assertEqual(row_b['win_rate'], 0.8)

    @patch('src.learning.meta_agent.sqlite3.connect')
    def test_optimize_roles_promotes_better_model(self, mock_connect):
        mock_connect.return_value.__enter__.return_value = self.conn

        agent = MetaAgent(config_manager=self.mock_config_manager)

        # Run optimization
        agent.optimize_roles()

        # Check if save_llm_roles was called with updated config
        self.mock_config_manager.save_llm_roles.assert_called_once()

        args, _ = self.mock_config_manager.save_llm_roles.call_args
        new_roles = args[0]

        # Expect risk_analyst to be updated to gpt-4o
        self.assertEqual(new_roles['risk_analyst']['model'], 'gpt-4o')
        self.assertEqual(new_roles['risk_analyst']['provider'], 'openai')

    @patch('src.learning.meta_agent.sqlite3.connect')
    def test_optimize_roles_switches_provider_same_model_name(self, mock_connect):
        mock_connect.return_value.__enter__.return_value = self.conn

        # Insert Model C (Groq/Llama3) with perfect performance
        now_str = datetime.now(timezone.utc).isoformat()
        for i in range(6):
            sid = f"session_c_{i}"
            # 100% Win Rate for Groq
            self.cursor.execute("INSERT INTO trade_log (session_id, outcome, timestamp) VALUES (?, ?, ?)",
                                (sid, "WIN", now_str))
            self.cursor.execute("INSERT INTO llm_analysis_logs (session_id, role, provider, model) VALUES (?, ?, ?, ?)",
                                (sid, "risk_analyst", "groq", "llama3"))
        self.conn.commit()

        # Current config is Ollama/Llama3 (from setUp, which has 20% WR)
        # We expect it to switch to Groq/Llama3

        agent = MetaAgent(config_manager=self.mock_config_manager)
        agent.optimize_roles()

        self.mock_config_manager.save_llm_roles.assert_called_once()
        args, _ = self.mock_config_manager.save_llm_roles.call_args
        new_roles = args[0]

        self.assertEqual(new_roles['risk_analyst']['model'], 'llama3')
        self.assertEqual(new_roles['risk_analyst']['provider'], 'groq')

if __name__ == '__main__':
    unittest.main()
