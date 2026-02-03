import unittest
from unittest.mock import patch, MagicMock, ANY
import pandas as pd
import numpy as np
import os
import shutil
import logging
import time
from datetime import datetime
from src.backtesting.engine import BacktestEngine, BacktestConfigManager

class TestBacktestConfigManager(unittest.TestCase):
    def setUp(self):
        self.db_path = "test_backtest.db"
        self.config = BacktestConfigManager(self.db_path)

    def test_database_path(self):
        """Test that get_database_path returns the overridden path."""
        self.assertEqual(self.config.get_database_path(), self.db_path)

    def test_overrides(self):
        """Test that overrides work for optimized parameters."""
        overrides = {"Uptrend": {"rsi_len": 10}}
        self.config.set_override("optimized_parameters", overrides)

        params = self.config.get_optimized_parameters("Uptrend")
        self.assertEqual(params["rsi_len"], 10)

        # Test non-overridden regime
        params_none = self.config.get_optimized_parameters("NonExistentRegime")
        self.assertEqual(params_none, {})

    def test_delegation(self):
        """Test that calls are delegated to the real ConfigManager."""
        # This assumes ConfigManager has get_strategy_config.
        # We rely on the real ConfigManager singleton, which might be initialized or not.
        # To be safe, we check if it has the attribute.
        self.assertTrue(hasattr(self.config, "get_strategy_config"))

        # We can also verify it returns a dict (default behavior)
        self.assertIsInstance(self.config.get_strategy_config(), dict)

class TestBacktestEngine(unittest.TestCase):
    def setUp(self):
        self.data_dir = "test_data"
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

        self.csv_path = os.path.join(self.data_dir, "test_ocean.csv")
        self.db_path = os.path.join(self.data_dir, "test_lair.db")

        # Generate dummy data
        dates = pd.date_range(start="2023-01-01", periods=300, freq="1h")
        data = {
            "open": np.random.rand(300) * 100 + 20000,
            "high": np.random.rand(300) * 100 + 20100,
            "low": np.random.rand(300) * 100 + 19900,
            "close": np.random.rand(300) * 100 + 20000,
            "volume": np.random.rand(300) * 1000,
            "ethereum_close": np.random.rand(300) * 10 + 1500,
            "fear_greed": np.random.randint(0, 100, 300),
            "exchange_inflow": np.random.rand(300) * 100,
            "exchange_outflow": np.random.rand(300) * 100,
            "funding_rates_aggregated": np.random.randn(300) * 0.01,
            "sentiment_balance_total": np.random.randn(300)
        }
        df = pd.DataFrame(data, index=dates)
        df.to_csv(self.csv_path)

        self.engine = BacktestEngine(data_path=self.csv_path, db_path=self.db_path)

    def tearDown(self):
        # Shutdown logging to release file handles
        logging.shutdown()
        
        # Give a brief moment for OS to release handles
        time.sleep(0.1)
        
        if os.path.exists(self.data_dir):
            try:
                shutil.rmtree(self.data_dir)
            except PermissionError:
                # Retry once if Windows is locking files
                time.sleep(0.5)
                try:
                    shutil.rmtree(self.data_dir)
                except Exception as e:
                    print(f"Warning: Could not clean up {self.data_dir}: {e}")

    def test_setup_environment(self):
        """Test that the environment (DB) is set up correctly."""
        self.assertTrue(os.path.exists(self.db_path))
        # Verify globals were patched (indirectly)
        import src.database.manager
        self.assertEqual(src.database.manager.DB_FILE, self.db_path)

    @patch("src.backtesting.engine.SimulationBroker")
    @patch("src.backtesting.engine.EchoAnalyzer")
    def test_run_simulation(self, mock_echo, mock_broker):
        """Test the run method executes and returns metrics."""

        # Mock broker methods
        broker_instance = mock_broker.return_value
        broker_instance.get_usdt_balance.return_value = 10000.0
        broker_instance._read_wallet.return_value = {'assets': {}}
        broker_instance.place_order.return_value = {'status': 'FILLED'}

        # Mock EchoAnalyzer
        echo_instance = mock_echo.return_value

        # Run simulation
        results = self.engine.run(learning_enabled=False)

        self.assertIsInstance(results, dict)
        self.assertIn("total_return", results)
        self.assertIn("max_drawdown", results)
        self.assertIn("win_rate", results)
        self.assertIn("equity_curve", results)

        # Verify we processed data (should be len(df) - sma_long)
        # We created 300 rows, default SMA long is usually 200.
        # So it should run for ~100 iterations.
        # Just check it ran.
        self.assertTrue(len(results["equity_curve"]) > 0)

    @patch("src.backtesting.engine.SimulationBroker")
    @patch("src.backtesting.engine.EchoAnalyzer")
    def test_run_simulation_with_dates(self, mock_echo, mock_broker):
        """Test the run method with date filtering."""
        broker_instance = mock_broker.return_value
        broker_instance.get_usdt_balance.return_value = 10000.0
        broker_instance._read_wallet.return_value = {'assets': {}}

        # We need to mock get_sma_periods to return small values so the slice is enough
        # We can't easily mock ConfigManager methods directly via self.engine.config unless we wrap them.
        # But we can patch the method on the class ConfigManager or on the instance logic.

        # Let's use a context manager to patch ConfigManager.get_sma_periods
        with patch("src.config.manager.ConfigManager.get_sma_periods", return_value=(5, 10)):
             start_date = pd.Timestamp("2023-01-02")
             end_date = pd.Timestamp("2023-01-05")

             results = self.engine.run(learning_enabled=False, start_date=start_date, end_date=end_date)

             self.assertIsNotNone(results)
             # Range is 3 days + 1 = 4 days approx (depends on hours).
             # 2, 3, 4, 5.
             # 2023-01-02 00:00 to 2023-01-05 00:00
             # Data is hourly.

             self.assertTrue(len(results["equity_curve"]) > 0)

    def test_run_missing_file(self):
        """Test run handles missing file gracefully."""
        engine = BacktestEngine(data_path="non_existent.csv", db_path=self.db_path)

        # We expect a log critical and return None, but shouldn't crash
        with self.assertLogs(level='CRITICAL'):
            result = engine.run()
            self.assertIsNone(result)

if __name__ == '__main__':
    unittest.main()
