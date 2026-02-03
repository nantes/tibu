import unittest
import sqlite3
import pandas as pd
from datetime import datetime, timezone, timedelta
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
                entry_price REAL,
                pnl_percent REAL,
                market_regime TEXT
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
        self.assertIn("score", row_b)

    @patch('src.learning.meta_agent.sqlite3.connect')
    def test_optimize_roles_prefers_lower_drawdown(self, mock_connect):
        mock_connect.return_value.__enter__.return_value = self.conn

        # Scenario:
        # Current Model: High Risk (WR 60%, DD -50%)
        # Challenger: Moderate Risk (WR 55%, DD -5%)
        #
        # Old Logic (Win Rate based): Challenger (55%) < Current (60%) + 5% -> No Switch.
        # New Logic (Score based):
        # Current Score ~= 0.6 * VolumeFactor * (1 - 0.5) = 0.3 (approx)
        # Challenger Score ~= 0.55 * VolumeFactor * (1 - 0.05) = 0.52 (approx)
        # Challenger (0.52) > Current (0.3) + 0.05 -> SWITCH!

        now = datetime.now(timezone.utc)

        # Insert High Risk (Current)
        # 10 Trades: 6 Wins (+50% each), 4 Losses (-50% each)
        # We interleave them to create drawdown.
        # Actually, simpler: 4 losses first, then 6 wins.
        # Start 1.0 -> 0.5 -> 0.25 -> 0.125 -> 0.0625. Massive DD.

        for i in range(10):
            sid = f"session_high_risk_{i}"
            if i < 4:
                outcome = "LOSS"
                pnl = -0.50
            else:
                outcome = "WIN"
                pnl = 0.50

            self.cursor.execute("INSERT INTO trade_log (session_id, outcome, timestamp, pnl_percent) VALUES (?, ?, ?, ?)",
                                (sid, outcome, (now - timedelta(days=10-i)).isoformat(), pnl))
            self.cursor.execute("INSERT INTO llm_analysis_logs (session_id, role, provider, model) VALUES (?, ?, ?, ?)",
                                (sid, "growth_analyst", "ollama", "high_risk"))

        # Insert Safe (Challenger)
        # 10 Trades: 5 Wins (+5%), 5 Losses (-2%). WR 50%.
        # Interleaved.

        for i in range(10):
            sid = f"session_safe_{i}"
            if i % 2 == 0:
                outcome = "WIN"
                pnl = 0.05
            else:
                outcome = "LOSS"
                pnl = -0.02

            self.cursor.execute("INSERT INTO trade_log (session_id, outcome, timestamp, pnl_percent) VALUES (?, ?, ?, ?)",
                                (sid, outcome, (now - timedelta(days=10-i)).isoformat(), pnl))
            self.cursor.execute("INSERT INTO llm_analysis_logs (session_id, role, provider, model) VALUES (?, ?, ?, ?)",
                                (sid, "growth_analyst", "ollama", "safe_mode"))

        self.conn.commit()

        # Mock Config: Current is "high_risk" for growth_analyst
        self.mock_config_manager.get_llm_config.return_value = {
            "provider": "ollama",
            "model": "high_risk",
            "agent_roles": {
                "growth_analyst": {"provider": "ollama", "model": "high_risk"}
            }
        }

        agent = MetaAgent(config_manager=self.mock_config_manager)
        agent.optimize_roles()

        self.mock_config_manager.save_llm_roles.assert_called_once()
        args, _ = self.mock_config_manager.save_llm_roles.call_args
        new_roles = args[0]

        # Should promote safe_mode despite lower WR (50% vs 60%) because Score is better
        self.assertEqual(new_roles['growth_analyst']['model'], 'safe_mode')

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

    @patch('src.learning.meta_agent.sqlite3.connect')
    def test_evaluate_performance_calculates_drawdown(self, mock_connect):
        mock_connect.return_value.__enter__.return_value = self.conn

        # Scenario:
        # Model D (DeepSeek) has a sequence of trades:
        # 1. WIN (+10%)
        # 2. LOSS (-5%)
        # 3. LOSS (-5%)
        # 4. WIN (+20%)
        #
        # Equity Curve:
        # Start: 1.0
        # 1. 1.0 * 1.10 = 1.10 (Peak 1.10) -> DD 0%
        # 2. 1.10 * 0.95 = 1.045 (Peak 1.10) -> DD (1.045-1.10)/1.10 = -0.05 (-5%)
        # 3. 1.045 * 0.95 = 0.99275 (Peak 1.10) -> DD (0.99275-1.10)/1.10 = -0.0975 (-9.75%) -> Max DD so far
        # 4. 0.99275 * 1.20 = 1.1913 (New Peak 1.1913) -> DD 0%

        now = datetime.now(timezone.utc)

        trades = [
            (0.10, "WIN", (now - timedelta(days=4)).isoformat()),
            (-0.05, "LOSS", (now - timedelta(days=3)).isoformat()),
            (-0.05, "LOSS", (now - timedelta(days=2)).isoformat()),
            (0.20, "WIN", (now - timedelta(days=1)).isoformat())
        ]

        for i, (pnl, outcome, ts) in enumerate(trades):
            sid = f"session_d_{i}"
            self.cursor.execute(
                "INSERT INTO trade_log (session_id, outcome, timestamp, pnl_percent) VALUES (?, ?, ?, ?)",
                (sid, outcome, ts, pnl)
            )
            self.cursor.execute(
                "INSERT INTO llm_analysis_logs (session_id, role, provider, model) VALUES (?, ?, ?, ?)",
                (sid, "portfolio_manager", "deepseek", "v2")
            )
        self.conn.commit()

        agent = MetaAgent(config_manager=self.mock_config_manager)
        df = agent.evaluate_performance()

        row_d = df[df['model'] == 'v2'].iloc[0]

        # Expected Max Drawdown is approx -0.0975
        self.assertAlmostEqual(row_d['max_drawdown'], -0.0975, places=4)

        # Verify Fallback Logic (Missing PnL)
        # Model E (Legacy)
        # 1. WIN (Assume +0.02) -> 1.02
        # 2. LOSS (Assume -0.01) -> 1.02 * 0.99 = 1.0098 (Peak 1.02) -> DD (1.0098-1.02)/1.02 = -0.01 (-1%)

        sid_e1 = "session_e_1"
        self.cursor.execute(
            "INSERT INTO trade_log (session_id, outcome, timestamp, pnl_percent) VALUES (?, ?, ?, ?)",
            (sid_e1, "WIN", (now - timedelta(days=2)).isoformat(), None) # None pnl
        )
        self.cursor.execute(
            "INSERT INTO llm_analysis_logs (session_id, role, provider, model) VALUES (?, ?, ?, ?)",
            (sid_e1, "portfolio_manager", "openai", "legacy")
        )

        sid_e2 = "session_e_2"
        self.cursor.execute(
            "INSERT INTO trade_log (session_id, outcome, timestamp, pnl_percent) VALUES (?, ?, ?, ?)",
            (sid_e2, "LOSS", (now - timedelta(days=1)).isoformat(), None) # None pnl
        )
        self.cursor.execute(
            "INSERT INTO llm_analysis_logs (session_id, role, provider, model) VALUES (?, ?, ?, ?)",
            (sid_e2, "portfolio_manager", "openai", "legacy")
        )
        self.conn.commit()

        df = agent.evaluate_performance()
        row_e = df[df['model'] == 'legacy'].iloc[0]

        # Drawdown should be approx -0.01
        self.assertAlmostEqual(row_e['max_drawdown'], -0.01, places=4)

    @patch('src.learning.meta_agent.GeneticOptimizer')
    @patch('src.learning.meta_agent.sqlite3.connect')
    def test_optimize_strategy_updates_weights(self, mock_connect, mock_optimizer_cls):
        mock_connect.return_value.__enter__.return_value = self.conn

        # Setup Mock Optimizer
        mock_optimizer_instance = mock_optimizer_cls.return_value
        # Return different weights to trigger save
        mock_optimizer_instance.optimize.return_value = {"technical": 2.0}

        # Setup Mock Config Manager
        self.mock_config_manager.get_weights_for_regime.return_value = {"technical": 1.0}
        self.mock_config_manager.get_strategy_config.return_value = {"params": {"confluence_threshold": 0.55}}
        self.mock_config_manager.get_fng_aggression_factor.return_value = 0.15

        # Insert enough trades for a regime
        now = datetime.now(timezone.utc)
        for i in range(6): # > 5
            sid = f"session_strat_{i}"
            self.cursor.execute(
                "INSERT INTO trade_log (session_id, outcome, timestamp, market_regime) VALUES (?, ?, ?, ?)",
                (sid, "WIN", now.isoformat(), "Uptrend")
            )
        self.conn.commit()

        agent = MetaAgent(config_manager=self.mock_config_manager)
        agent.optimize_strategy()

        # Check if GeneticOptimizer was initialized with correct params
        mock_optimizer_cls.assert_called_with(
            population_size=30,
            generations=50,
            mutation_rate=0.4,
            crossover_rate=0.5,
            mutation_range=1.0,
            confluence_threshold=0.55,
            fng_aggression_factor=0.15
        )

        # Check if optimize was called
        mock_optimizer_instance.optimize.assert_called()

        # Check if save_weights was called
        self.mock_config_manager.save_weights.assert_called_with("Uptrend", {"technical": 2.0})

    @patch('src.learning.meta_agent.StrategyParameterOptimizer')
    @patch('src.learning.meta_agent.BacktestEngine')
    @patch('src.learning.meta_agent.os.path.exists')
    @patch('src.learning.meta_agent.sqlite3.connect')
    def test_optimize_strategy_parameters(self, mock_connect, mock_path_exists, mock_engine_cls, mock_optimizer_cls):
        mock_connect.return_value.__enter__.return_value = self.conn
        mock_path_exists.return_value = True

        # Setup mocks
        mock_optimizer_instance = mock_optimizer_cls.return_value
        # Return different params for different regimes to verify loop
        # optimize returns (params, fitness, metrics)
        mock_optimizer_instance.optimize.side_effect = [
            ({"rsi_len": 14}, 0.8, {"final_mutation_rate": 0.2}), # Uptrend
            ({"rsi_len": 20}, 0.7, {"final_mutation_rate": 0.3}), # Downtrend
            ({"rsi_len": 25}, 0.6, {"final_mutation_rate": 0.4})  # Sideways
        ]

        self.mock_config_manager.get_parameter_optimization_interval_hours.return_value = 24

        agent = MetaAgent(config_manager=self.mock_config_manager)
        agent.llm_analyzer.get_strategy_suggestions = MagicMock(return_value={})
        agent.optimize_strategy_parameters()

        # Check BacktestEngine initialized correctly
        mock_engine_cls.assert_called_with(data_path="data/master_ocean.csv", db_path=":memory:", data_freshness_hours=24)

        # Check Optimizer initialized correctly
        mock_optimizer_cls.assert_called_with(
            mock_engine_cls.return_value,
            population_size=10,
            generations=5,
            mutation_rate=0.2,
            crossover_rate=0.5,
            elite_size=2
        )

        # Check optimize calls
        from unittest.mock import call
        expected_optimize_calls = [
            call("Uptrend", suggestions={}), 
            call("Downtrend", suggestions={}), 
            call("Sideways", suggestions={})
        ]
        mock_optimizer_instance.optimize.assert_has_calls(expected_optimize_calls, any_order=True)

        # Check config saving
        # The params are modified with _stability_score and _final_mutation_rate inside the function
        self.mock_config_manager.save_optimized_parameters.assert_any_call("Uptrend", {"rsi_len": 14, "_stability_score": 0.8, "_final_mutation_rate": 0.2})
        self.mock_config_manager.save_optimized_parameters.assert_any_call("Downtrend", {"rsi_len": 20, "_stability_score": 0.7, "_final_mutation_rate": 0.3})
        self.mock_config_manager.save_optimized_parameters.assert_any_call("Sideways", {"rsi_len": 25, "_stability_score": 0.6, "_final_mutation_rate": 0.4})

        # Check timestamp save
        self.mock_config_manager.save_last_parameter_optimization_timestamp.assert_called_once()

    @patch('src.learning.meta_agent.TelegramBot')
    @patch('src.learning.meta_agent.StrategyParameterOptimizer')
    @patch('src.learning.meta_agent.BacktestEngine')
    @patch('src.learning.meta_agent.os.path.exists')
    @patch('src.learning.meta_agent.sqlite3.connect')
    def test_optimize_strategy_parameters_detects_drift_and_alerts(self, mock_connect, mock_path_exists, mock_engine_cls, mock_optimizer_cls, mock_telegram_bot_cls):
        mock_connect.return_value.__enter__.return_value = self.conn
        mock_path_exists.return_value = True

        # Setup Optimizer Mocks
        mock_optimizer_instance = mock_optimizer_cls.return_value

        # Scenario:
        # Uptrend: RSI 14 -> 20 (Change 42% > 20% Threshold) -> Drift Alert
        # Downtrend: RSI 20 -> 21 (Change 5% < 20% Threshold) -> No Alert
        # Sideways: RSI 30 -> 30 (No Change) -> No Alert

        mock_optimizer_instance.optimize.side_effect = [
            ({"rsi_len": 20}, 0.8, {}), # Uptrend
            ({"rsi_len": 21}, 0.7, {}), # Downtrend
            ({"rsi_len": 30}, 0.6, {})  # Sideways
        ]

        # Mock existing config parameters (Old Params)
        # We need to mock get_optimized_parameters to return specific values for each regime

        def side_effect_get_optimized(regime):
            if regime == "Uptrend":
                return {"rsi_len": 14} # Old: 14, New: 20
            elif regime == "Downtrend":
                return {"rsi_len": 20} # Old: 20, New: 21
            elif regime == "Sideways":
                return {"rsi_len": 30} # Old: 30, New: 30
            return {}

        self.mock_config_manager.get_optimized_parameters.side_effect = side_effect_get_optimized
        self.mock_config_manager.get_parameter_optimization_interval_hours.return_value = 24

        # Mock Telegram Config
        self.mock_config_manager.get_telegram_config.return_value = {
            "enabled": True,
            "bot_token": "fake_token",
            "chat_id": "fake_chat_id"
        }

        # Setup Telegram Bot Mock
        mock_bot_instance = mock_telegram_bot_cls.return_value

        agent = MetaAgent(config_manager=self.mock_config_manager)
        agent.llm_analyzer.get_strategy_suggestions = MagicMock(return_value={})
        agent.optimize_strategy_parameters()

        # Verify Telegram Alert was sent
        mock_telegram_bot_cls.assert_called_with("fake_token", "fake_chat_id")
        mock_bot_instance.send_message.assert_called_once()

        # Verify content of the message
        call_args = mock_bot_instance.send_message.call_args
        message = call_args[0][0]

        self.assertIn("PARAMETER DRIFT DETECTED", message)
        self.assertIn("Uptrend: rsi_len changed from 14 to 20", message)
        self.assertNotIn("Downtrend", message) # Should not be in alert
        self.assertNotIn("Sideways", message) # Should not be in alert

if __name__ == '__main__':
    unittest.main()
