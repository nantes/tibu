import unittest
from unittest.mock import patch, MagicMock, ANY
import time
from src.main import TiburonBot

class TestCircuitBreaker(unittest.TestCase):

    @patch('src.main.setup_logger')
    @patch('src.main.load_dotenv')
    @patch('src.main.ConfigManager')
    @patch('src.main.MexcBroker')
    @patch('src.main.initialize_database')
    @patch('src.main.SentimentAnalyzer')
    @patch('src.main.EchoAnalyzer')
    @patch('src.main.EcosystemAnalyzer')
    @patch('src.main.LiquidityAnalyzer')
    @patch('src.main.LLMAnalyzer')
    def setUp(self, mock_llm, mock_liq, mock_eco, mock_echo, mock_sent, mock_db, mock_broker, mock_config, mock_dotenv, mock_logger):
        self.mock_config_instance = MagicMock()
        mock_config.return_value = self.mock_config_instance

        # Default config mocks
        self.mock_config_instance.is_simulation_mode.return_value = True
        self.mock_config_instance.get_database_path.return_value = ':memory:'
        self.mock_config_instance.get_microstructure_config.return_value = {}
        self.mock_config_instance.get_target_slugs.return_value = ['btc']
        self.mock_config_instance.get_full_cycle_interval.return_value = 60
        self.mock_config_instance.get_light_cycle_interval.return_value = 360
        self.mock_config_instance.is_light_cycle_enabled.return_value = False

        # Circuit Breaker defaults
        self.mock_config_instance.get_circuit_breaker_failure_threshold.return_value = 0.3
        self.mock_config_instance.get_circuit_breaker_cooldown.return_value = 300

        self.bot = TiburonBot()

    def test_run_analysis_cycle_returns_false_on_missing_symbol(self):
        """Test that _run_analysis_cycle returns False if MEXC symbol is missing."""
        self.mock_config_instance.get_mexc_symbol.return_value = None
        result = self.bot._run_analysis_cycle('btc')
        self.assertFalse(result)

    @patch('src.main.get_all_metrics')
    def test_run_analysis_cycle_returns_false_on_empty_price(self, mock_get_metrics):
        """Test that _run_analysis_cycle returns False if price data is empty."""
        self.mock_config_instance.get_mexc_symbol.return_value = 'BTCUSDT'
        self.mock_config_instance.get_trading_mode.return_value = 'swing'
        self.mock_config_instance.get_timeframes.return_value = {'primary': '1d'}

        # Mock empty data
        mock_get_metrics.return_value = {'ohlcv': []}

        result = self.bot._run_analysis_cycle('btc')
        self.assertFalse(result)

    @patch('src.main.get_batch_metrics')
    @patch('src.main.time')
    def test_circuit_breaker_triggers(self, mock_time, mock_batch_metrics):
        """Test that the circuit breaker triggers when failure rate exceeds threshold."""
        # Arrange
        target_slugs = ['asset1', 'asset2', 'asset3', 'asset4']
        self.mock_config_instance.get_target_slugs.return_value = target_slugs
        self.mock_config_instance.get_circuit_breaker_failure_threshold.return_value = 0.5 # 50%
        self.mock_config_instance.get_circuit_breaker_cooldown.return_value = 999

        # Mock batch metrics
        mock_batch_metrics.return_value = {}

        # Mock _run_analysis_cycle to fail for first 2 assets (50%)
        # side_effect: asset1 -> False, asset2 -> False, asset3 -> True, asset4 -> True
        # NOTE: The loop logic counts failures. If we fail 2 out of 4, rate is 0.5, which is >= 0.5.
        # We need to patch the bot's _run_analysis_cycle method

        original_run_cycle = self.bot._run_analysis_cycle
        self.bot._run_analysis_cycle = MagicMock(side_effect=[False, False, True, True])

        # Mock time.time to control flow
        # 1. First call: setup (start loop)
        # 2. Second call: inside loop (now >= timestamp) -> Return a time > timestamp
        # 3. Third call: inside circuit breaker sleep logic? No, mocked sleep handles it.
        # Let's just make time.time() always return a large number so `now >= self.next_full_cycle_timestamp` is True
        start_time = 1000000
        mock_time.time.return_value = start_time
        self.bot.next_full_cycle_timestamp = start_time - 1

        # Mock sleep to raise SystemExit when called with cooldown, to break infinite loop
        def sleep_side_effect(seconds):
            if seconds == 999: # The cooldown value
                raise SystemExit("Circuit Breaker Sleep Triggered")
            return None

        mock_time.sleep.side_effect = sleep_side_effect
        mock_time.ctime.return_value = "TestTime"

        # Act
        with self.assertRaises(SystemExit) as cm:
            self.bot.run()

        # Assert
        self.assertEqual(str(cm.exception), "Circuit Breaker Sleep Triggered")

        # Verify next timestamp was updated to start_time + cooldown
        # Note: status is overwritten to "APAGANDO" in finally block, so we don't check it here.
        self.assertEqual(self.bot.next_full_cycle_timestamp, start_time + 999)

        # Verify _run_analysis_cycle was called for all assets (it iterates all before checking threshold)
        self.assertEqual(self.bot._run_analysis_cycle.call_count, 4)

if __name__ == '__main__':
    unittest.main()
