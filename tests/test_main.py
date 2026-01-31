import unittest
from unittest.mock import patch, MagicMock, ANY
import pandas as pd
import time
from src.main import TiburonBot

class TestTiburonBot(unittest.TestCase):
    @patch('src.main.setup_logger')
    @patch('src.main.load_dotenv')
    @patch('src.main.ConfigManager')
    @patch('src.main.MexcBroker')
    @patch('src.main.initialize_database')
    @patch('src.main.SentimentAnalyzer')
    @patch('src.main.EchoAnalyzer')
    @patch('src.main.SatelliteAnalyzer')
    @patch('src.main.WhaleAlertAnalyzer')
    @patch('src.main.LiquidityAnalyzer')
    @patch('src.main.MetaAgent')
    @patch('src.main.TelegramBot')
    @patch('src.main.DiscordBot')
    @patch('src.main.PerformanceMonitor')
    @patch('src.main.LLMAnalyzer')
    def setUp(self, mock_llm, mock_perf, mock_discord, mock_telegram, mock_meta, mock_liquid,
              mock_whale, mock_sat, mock_echo, mock_sent, mock_db, mock_broker, mock_config,
              mock_dotenv, mock_logger):

        # Setup Config Mock
        self.mock_config_instance = MagicMock()
        mock_config.return_value = self.mock_config_instance

        # Default Config Values
        self.mock_config_instance.is_simulation_mode.return_value = False
        self.mock_config_instance.is_paper_trading_mode.return_value = False
        self.mock_config_instance.get_database_path.return_value = ":memory:"
        self.mock_config_instance.get_llm_config.return_value = {"model": "llama3", "enabled": True}
        self.mock_config_instance.get_echo_similarity_threshold.return_value = 0.8
        self.mock_config_instance.get_config_value.return_value = {} # For satellite
        self.mock_config_instance.get_whale_alert_config.return_value = {}
        self.mock_config_instance.get_microstructure_config.return_value = {}
        self.mock_config_instance.get_target_slugs.return_value = ['bitcoin']
        self.mock_config_instance.get_mexc_symbol.return_value = "BTCUSDT"
        self.mock_config_instance.get_bybit_symbol.return_value = "BTCUSDT"
        self.mock_config_instance.get_telegram_config.return_value = {"enabled": True}
        self.mock_config_instance.get_discord_config.return_value = {"enabled": False}
        self.mock_config_instance.get_sensory_health_threshold.return_value = 0.5
        self.mock_config_instance.get_trading_mode.return_value = "swing"
        self.mock_config_instance.get_timeframes.return_value = {"primary": "1d", "secondary": "1h"}
        self.mock_config_instance.get_sma_periods.return_value = (50, 200)
        self.mock_config_instance.get_threshold_pct.return_value = 0.05
        self.mock_config_instance.get_weights_for_regime.return_value = {'technical': 1.0}
        self.mock_config_instance.get_strategy_config.return_value = {"name": "ConfluenceStrategy", "params": {}}
        self.mock_config_instance.get_atr_length.return_value = 14
        self.mock_config_instance.use_dynamic_risk.return_value = False
        self.mock_config_instance.get_stop_loss_pct.return_value = 0.02
        self.mock_config_instance.get_take_profit_pct.return_value = 0.04
        self.mock_config_instance.get_risk_pct.return_value = 0.01
        self.mock_config_instance.get_circuit_breaker_failure_threshold.return_value = 0.3
        self.mock_config_instance.get_circuit_breaker_cooldown.return_value = 300
        self.mock_config_instance.get_target_cashtag.return_value = "$BTC"
        self.mock_config_instance.get_stocktwits_symbol.return_value = "BTC.X"
        self.mock_config_instance.get_volatility_min_threshold.return_value = 0.0
        self.mock_config_instance.get_volatility_max_threshold.return_value = 100.0
        self.mock_config_instance.get_fng_aggression_factor.return_value = 1.0
        self.mock_config_instance.get_sl_atr_multiplier.return_value = 1.5
        self.mock_config_instance.get_tp_atr_multiplier.return_value = 3.0


        # Setup Broker Mock
        self.mock_broker_instance = MagicMock()
        mock_broker.return_value = self.mock_broker_instance
        self.mock_broker_instance.get_usdt_balance.return_value = 1000.0

        # Initialize Bot
        self.bot = TiburonBot()

        # Save mocks for individual tests
        self.mock_telegram_bot = self.bot.telegram_bot
        self.mock_performance_monitor = self.bot.performance_monitor
        self.mock_meta_agent = self.bot.meta_agent

    def test_initialization(self):
        """Test that TiburonBot initializes all components correctly."""
        self.assertIsInstance(self.bot, TiburonBot)
        self.assertIsNotNone(self.bot.broker)
        self.assertIsNotNone(self.bot.meta_agent)
        self.assertIn('bitcoin', self.bot.liquidity_analyzers)

    @patch('src.main.get_latest_ohlcv')
    @patch('src.main.update_latest_price')
    @patch('src.main.MarketDataContext')
    def test_run_light_cycle(self, mock_mdc, mock_update_price, mock_get_ohlcv):
        """Test the light cycle execution."""
        # Arrange
        mock_get_ohlcv.return_value = [
            {"datetime": "2023-01-01T00:00:00Z", "close": 50000.0}
        ]

        # Act
        self.bot.run_light_cycle()

        # Assert
        mock_get_ohlcv.assert_called_with(slug='bitcoin')
        # Check if update_latest_price was called with correct args (timestamp, symbol, price)
        # 1672531200 is 2023-01-01T00:00:00Z
        mock_update_price.assert_called_once()
        args, _ = mock_update_price.call_args
        self.assertEqual(args[1], "BTCUSDT")
        self.assertEqual(args[2], 50000.0)

    @patch('src.main.get_all_metrics')
    @patch('src.main.get_funding_rate_history')
    @patch('src.main.get_open_interest_history')
    @patch('src.main.get_mexc_candles')
    @patch('src.main.detect_market_regime')
    @patch('src.main.STRATEGY_MAP')
    @patch('src.main.AnalysisEngine')
    @patch('src.main.calculate_position_size')
    @patch('src.main.record_trade')
    @patch('src.main.check_and_update_trades')
    @patch('src.main.analyze_performance') # Explicitly mock global functions
    @patch('src.main.get_vision_signal')
    @patch('src.main.get_fear_and_greed_index')
    @patch('src.main.get_fear_greed_signal')
    @patch('src.main.analyze_derivatives_data')
    @patch('src.main.get_derivatives_signal')
    @patch('src.main.analyze_onchain_data')
    @patch('src.main.get_onchain_signal')
    @patch('src.main.get_normalized_atr')
    @patch('src.main.get_volatility_signal')
    @patch('src.main.get_microstructure_signal')
    @patch('src.main.save_llm_analysis_log')
    @patch('src.main.save_timeseries_data')
    def test_run_analysis_cycle_long_signal(self, mock_save_ts, mock_save_llm, mock_get_micro, mock_get_vol, mock_get_norm_atr,
                                            mock_get_onchain_sig, mock_analyze_onchain, mock_get_deriv_sig, mock_analyze_deriv,
                                            mock_get_fg_sig, mock_get_fg_idx, mock_get_vision,
                                            mock_analyze_perf, mock_check_trades, mock_record, mock_calc_size,
                                            mock_engine_cls, mock_strategies, mock_detect_regime,
                                            mock_get_candles, mock_get_oi, mock_get_fr, mock_get_metrics):
        """Test a full analysis cycle resulting in a LONG trade."""

        # Mock Data
        mock_get_metrics.return_value = {
            'ohlcv': [{'datetime': '2023-01-01', 'open': 90, 'high': 110, 'low': 80, 'close': 100, 'volume': 1000}],
            'sentiment': {'fused_score': 0.5},
            'onchain': {},
            'social_volume': 100
        }
        mock_get_fr.return_value = [{'fundingRate': 0.001}]
        mock_get_oi.return_value = [{'openInterest': 100000}]
        # Ensure DataFrame has OHLCV columns for indicators
        mock_get_candles.return_value = pd.DataFrame({
            'open': [90], 'high': [110], 'low': [80], 'close': [100], 'volume': [1000]
        })
        mock_get_fg_idx.return_value = 50

        mock_detect_regime.return_value = "UPTREND"

        # Configure Broker Mock to return a valid order object
        self.bot.broker.place_order.return_value = {'orderId': '12345'}

        # Mock Strategy & Engine
        mock_strategy = MagicMock()
        mock_strategies.get.return_value = MagicMock(return_value=mock_strategy)

        mock_engine_instance = MagicMock()
        mock_engine_cls.return_value = mock_engine_instance
        # Mock Signals
        mock_engine_instance.get_technical_signal.return_value = 1
        mock_engine_instance.analyze.return_value = "LONG"

        # Mock Position Size
        mock_calc_size.return_value = 0.5

        # Mock LLM
        self.bot.llm_analyzer.get_llm_signal.return_value = {"decision": "LONG", "trace": []}

        # Mock Satellite & Whale
        self.bot.satellite_analyzer.get_satellite_signal.return_value = 0
        self.bot.whale_alert_analyzer.get_signal.return_value = 0

        # Mock Liquidity Analyzer instance
        self.bot.liquidity_analyzers['bitcoin'] = MagicMock()

        # Set check_and_update_trades return value to True to verify cache refresh
        mock_check_trades.return_value = True

        # Act
        success = self.bot._run_analysis_cycle('bitcoin')

        # Assert
        self.assertTrue(success)
        mock_detect_regime.assert_called()
        self.bot.broker.place_order.assert_called_with(
            symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=0.5, price=100
        )
        self.bot.broker.place_sl_tp_order.assert_called() # Check SL/TP placement
        mock_record.assert_called()
        mock_check_trades.assert_called()
        # Verify EchoAnalyzer cache refresh is called when trades are updated
        self.bot.echo_analyzer.refresh_cache.assert_called()

    @patch('src.main.get_all_metrics')
    @patch('src.main.get_funding_rate_history')
    @patch('src.main.get_open_interest_history')
    @patch('src.main.get_mexc_candles')
    @patch('src.main.detect_market_regime')
    @patch('src.main.STRATEGY_MAP')
    @patch('src.main.AnalysisEngine')
    @patch('src.main.calculate_position_size')
    @patch('src.main.record_trade')
    @patch('src.main.check_and_update_trades')
    @patch('src.main.analyze_performance')
    @patch('src.main.get_vision_signal')
    @patch('src.main.get_fear_and_greed_index')
    @patch('src.main.get_fear_greed_signal')
    @patch('src.main.analyze_derivatives_data')
    @patch('src.main.get_derivatives_signal')
    @patch('src.main.analyze_onchain_data')
    @patch('src.main.get_onchain_signal')
    @patch('src.main.get_normalized_atr')
    @patch('src.main.get_volatility_signal')
    @patch('src.main.get_microstructure_signal')
    @patch('src.main.save_llm_analysis_log')
    @patch('src.main.save_timeseries_data')
    def test_run_analysis_cycle_no_trade_update(self, mock_save_ts, mock_save_llm, mock_get_micro, mock_get_vol, mock_get_norm_atr,
                                            mock_get_onchain_sig, mock_analyze_onchain, mock_get_deriv_sig, mock_analyze_deriv,
                                            mock_get_fg_sig, mock_get_fg_idx, mock_get_vision,
                                            mock_analyze_perf, mock_check_trades, mock_record, mock_calc_size,
                                            mock_engine_cls, mock_strategies, mock_detect_regime,
                                            mock_get_candles, mock_get_oi, mock_get_fr, mock_get_metrics):
        """Test a full analysis cycle where no trades are updated, ensuring cache is NOT refreshed."""

        # Mock Data (Minimal setup for success)
        mock_get_metrics.return_value = {
            'ohlcv': [{'datetime': '2023-01-01', 'open': 90, 'high': 110, 'low': 80, 'close': 100, 'volume': 1000}],
            'sentiment': {'fused_score': 0.5},
            'onchain': {},
            'social_volume': 100
        }
        mock_get_fr.return_value = [{'fundingRate': 0.001}]
        mock_get_oi.return_value = [{'openInterest': 100000}]
        mock_get_candles.return_value = pd.DataFrame({
            'open': [90], 'high': [110], 'low': [80], 'close': [100], 'volume': [1000]
        })
        mock_get_fg_idx.return_value = 50
        mock_detect_regime.return_value = "UPTREND"
        self.bot.broker.place_order.return_value = {'orderId': '12345'}

        mock_strategy = MagicMock()
        mock_strategies.get.return_value = MagicMock(return_value=mock_strategy)
        mock_engine_instance = MagicMock()
        mock_engine_cls.return_value = mock_engine_instance
        mock_engine_instance.get_technical_signal.return_value = 1
        mock_engine_instance.analyze.return_value = "LONG"
        mock_calc_size.return_value = 0.5
        self.bot.llm_analyzer.get_llm_signal.return_value = {"decision": "LONG", "trace": []}
        self.bot.satellite_analyzer.get_satellite_signal.return_value = 0
        self.bot.whale_alert_analyzer.get_signal.return_value = 0
        self.bot.liquidity_analyzers['bitcoin'] = MagicMock()

        # Set check_and_update_trades return value to False
        mock_check_trades.return_value = False

        # Act
        success = self.bot._run_analysis_cycle('bitcoin')

        # Assert
        self.assertTrue(success)
        mock_check_trades.assert_called()
        # Verify EchoAnalyzer cache refresh is NOT called
        self.bot.echo_analyzer.refresh_cache.assert_not_called()

    @patch('src.main.get_all_metrics')
    @patch('src.main.get_mexc_candles')
    def test_sensory_health_check_failure(self, mock_get_candles, mock_get_metrics):
        """Test that analysis aborts if sensory health is low."""
        # Return empty data to simulate sensor failure
        mock_get_metrics.return_value = {}
        mock_get_candles.return_value = pd.DataFrame()

        # Also ensure other fetchers fail or return empty/default
        # In _run_analysis_cycle, we use defaults if fetchers fail,
        # but health check counts active sensors.

        self.mock_config_instance.get_sensory_health_threshold.return_value = 0.9 # High threshold

        # Act
        success = self.bot._run_analysis_cycle('bitcoin')

        # Assert
        self.assertFalse(success)
        # Broker should NOT be called
        self.bot.broker.place_order.assert_not_called()

    def test_handle_telegram_commands(self):
        """Test telegram command handling."""
        # /status
        self.bot._handle_telegram_command("/status", [], "123")
        self.mock_telegram_bot.send_message.assert_called()
        args = self.mock_telegram_bot.send_message.call_args[0][0]
        self.assertIn("TIBURÓN STATUS", args)

        # /force
        self.bot._handle_telegram_command("/force", [], "123")
        self.assertTrue(self.bot.wake_event.is_set())

        # /stop
        self.bot._handle_telegram_command("/stop", [], "123")
        self.assertTrue(self.bot.shutdown_event.is_set())

if __name__ == '__main__':
    unittest.main()
