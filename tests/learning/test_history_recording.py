import pytest
import sqlite3
import pandas as pd
import os
import json
from unittest.mock import MagicMock, patch
from src.learning.meta_agent import MetaAgent
from src.config.manager import ConfigManager
from src.database.manager import initialize_database, save_strategy_parameters

class TestHistoryRecording:

    @pytest.fixture
    def db_path(self, tmp_path):
        # Create a temporary DB file
        d = tmp_path / "data"
        d.mkdir()
        db_file = d / "test_history.db"
        return str(db_file)

    @pytest.fixture
    def config_manager(self, db_path):
        cm = MagicMock(spec=ConfigManager)
        cm.get_database_path.return_value = db_path
        # Mock other needed methods
        cm.get_parameter_optimization_interval_hours.return_value = 24
        cm.get_last_parameter_optimization_timestamp.return_value = 0.0
        cm.save_optimized_parameters = MagicMock()
        cm.save_last_parameter_optimization_timestamp = MagicMock()
        return cm

    def test_save_strategy_parameters_direct(self, db_path):
        # Initialize DB
        initialize_database(db_path=db_path)

        regime = "Uptrend"
        params = {"rsi_len": 14, "sma_len": 50}
        score = 0.85

        save_strategy_parameters(regime, params, score, db_file=db_path)

        # Verify
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM strategy_parameter_history")
            rows = cursor.fetchall()

        assert len(rows) == 1
        assert rows[0][2] == regime
        assert rows[0][4] == score
        loaded_params = json.loads(rows[0][3])
        assert loaded_params == params

    @patch('src.learning.meta_agent.StrategyParameterOptimizer')
    @patch('src.learning.meta_agent.BacktestEngine')
    def test_meta_agent_integration(self, mock_engine, mock_optimizer_cls, db_path, config_manager):
        # Initialize DB
        initialize_database(db_path=db_path)

        # Setup MetaAgent
        agent = MetaAgent(config_manager=config_manager)

        # Mock Optimizer instance
        mock_optimizer = MagicMock()
        mock_optimizer_cls.return_value = mock_optimizer

        # Return different results for each regime
        # Regimes loop: ["Uptrend", "Downtrend", "Sideways"]
        # Note: The order of regimes in MetaAgent is hardcoded: ["Uptrend", "Downtrend", "Sideways"]
        # Updated to match new signature: (best_params, best_fitness, metrics)
        mock_optimizer.optimize.side_effect = [
            ({"rsi_len": 10}, 0.9, {}),  # Uptrend
            ({"rsi_len": 20}, 0.7, {}),  # Downtrend
            ({"rsi_len": 30}, 0.5, {})   # Sideways
        ]

        # Run optimization
        agent.optimize_strategy_parameters()

        # Verify DB
        with sqlite3.connect(db_path) as conn:
            df = pd.read_sql_query("SELECT * FROM strategy_parameter_history", conn)

        assert len(df) == 3

        # Check Uptrend
        uptrend_row = df[df['regime'] == 'Uptrend'].iloc[0]

        assert uptrend_row['score'] == 0.9
        assert json.loads(uptrend_row['parameters_json'])['rsi_len'] == 10
        # Check stability score injection
        assert json.loads(uptrend_row['parameters_json'])['_stability_score'] == 0.9

        # Verify ConfigManager was called
        assert config_manager.save_optimized_parameters.call_count == 3
