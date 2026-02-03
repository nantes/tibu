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
    @patch('src.main.VisualCortex')  # Mock VisualCortex class
    def setUp(self, mock_visual_cortex, mock_llm, mock_perf, mock_discord, mock_telegram, mock_meta, mock_liquid,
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
        self.mock_config_instance.get_satellite_config.return_value = {}
        self.mock_config_instance.get_microstructure_config.return_value = {}
        self.mock_config_instance.get_target_slugs.return_value = ['bitcoin']
        self.mock_config_instance.get_target_slug.return_value = 'bitcoin'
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

        # Setup VisualCortex Mock
        self.mock_vision_instance = MagicMock()
        mock_visual_cortex.return_value = self.mock_vision_instance
        self.mock_vision_instance.analyze_pattern.return_value = {
            "pattern": "Test", "signal": "NEUTRAL", "signal_value": 0, "confidence": 0, "reasoning": "Mock"
        }

        # Initialize Bot
        self.bot = TiburonBot()

        # Save mocks for individual tests
        self.mock_telegram_bot = self.bot.telegram_bot
        self.mock_performance_monitor = self.bot.performance_monitor
        self.mock_meta_agent = self.bot.meta_agent
        self.mock_vision = self.bot.visual_cortex

    def test_initialization(self):
        """Test that TiburonBot initializes all components correctly."""
        self.assertIsInstance(self.bot, TiburonBot)
        self.assertIsNotNone(self.bot.broker)
        self.assertIsNotNone(self.bot.meta_agent)
        self.assertIn('bitcoin', self.bot.liquidity_analyzers)

    @patch('src.main.get_mexc_candles')
    @patch('src.main.detect_market_regime')
    @patch('src.main.STRATEGY_MAP')
    @patch('src.main.AnalysisEngine')
    @patch('src.main.calculate_position_size')
    @patch('src.main.record_trade')
    @patch('src.main.get_normalized_atr')
    @patch('src.main.get_volatility_signal')
    @patch('src.main.get_microstructure_signal')
    @patch('src.main.pd.read_sql_query')
    @patch('src.main.get_open_trades')
    def test_run_analysis_cycle_long_signal(self, mock_get_open_trades, mock_read_sql, mock_get_micro, mock_get_vol, mock_get_norm_atr,
                                            mock_record, mock_calc_size, mock_engine_cls, mock_strategies, 
                                            mock_detect_regime, mock_get_candles):
        """Test a full analysis cycle resulting in a LONG trade."""

        # Mock Data
        mock_get_candles.return_value = pd.DataFrame({
            'open': [90]*100, 'high': [110]*100, 'low': [80]*100, 'close': [100]*100, 'volume': [1000]*100
        })
        mock_read_sql.return_value = pd.DataFrame() # Empty history for test
        mock_detect_regime.return_value = "UPTREND"
        mock_get_open_trades.return_value = [] # No open trades in DB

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
        
        # Ensure mocks return numbers
        mock_get_micro.return_value = 0.0
        mock_get_vol.return_value = 0.0
        mock_get_norm_atr.return_value = 0.01

        # Mock LLM (Deep Predator)
        self.bot.llm_analyzer.get_deep_predator_reasoning.return_value = {
            "decision": "LONG", 
            "confidence": 0.9, 
            "reasoning": "Go long!"
        }

        # Mock Satellite & Whale (already mocked in setUp but can be specific here)
        self.bot.satellite_analyzer.get_satellite_signal.return_value = 0
        self.bot.whale_alert_analyzer.get_signal.return_value = 0

        # Mock Visual Signal specifically for this test
        self.bot.visual_cortex.analyze_pattern.return_value = {
            "pattern": "Bull Flag", "signal": "BULLISH", "signal_value": 1, "confidence": 0.8, "reasoning": "Up we go"
        }

        # Mock Sentiment
        self.bot.sentiment_analyzer.get_fused_sentiment.return_value = {'fused_score': 0.8}

        # Act
        success = self.bot._run_analysis_cycle('bitcoin')

        # Assert
        self.assertTrue(success)
        mock_detect_regime.assert_called()
        self.bot.broker.place_order.assert_called_with(
            'BTCUSDT', 'BUY', 'MARKET', 0.5, price=100
        )
        mock_record.assert_called()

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

        # /stop (via signal simulation or direct command if implemented)
        # Assuming _signal_handler sets shutdown_event
        self.bot._signal_handler(15, None)
        self.assertTrue(self.bot.shutdown_event.is_set())

    @patch('src.main.get_mexc_candles')
    @patch('src.main.detect_market_regime')
    @patch('src.main.STRATEGY_MAP')
    @patch('src.main.AnalysisEngine')
    @patch('src.main.calculate_position_size')
    @patch('src.main.record_trade')
    @patch('src.main.get_normalized_atr')
    @patch('src.main.get_volatility_signal')
    @patch('src.main.get_microstructure_signal')
    @patch('src.main.pd.read_sql_query')
    @patch('src.main.get_open_trades')
    def test_run_analysis_cycle_requires_confirmation(self, mock_get_open_trades, mock_read_sql, mock_get_micro, mock_get_vol, mock_get_norm_atr,
                                            mock_record, mock_calc_size, mock_engine_cls, mock_strategies, 
                                            mock_detect_regime, mock_get_candles):
        """Test that trade execution waits for confirmation when configured."""
        
        # Override config to require confirmation
        self.mock_config_instance.get_telegram_config.return_value = {
            "enabled": True, "require_confirmation": True
        }

        # Mock Data Setup
        mock_get_candles.return_value = pd.DataFrame({
            'open': [90]*100, 'high': [110]*100, 'low': [80]*100, 'close': [100]*100, 'volume': [1000]*100
        })
        mock_read_sql.return_value = pd.DataFrame()
        mock_detect_regime.return_value = "UPTREND"
        mock_get_open_trades.return_value = []
        
        self.bot.broker.place_order.return_value = {'orderId': '12345'}
        mock_strategy = MagicMock()
        mock_strategies.get.return_value = MagicMock(return_value=mock_strategy)
        mock_engine_instance = MagicMock()
        mock_engine_cls.return_value = mock_engine_instance
        mock_engine_instance.get_technical_signal.return_value = 1
        mock_engine_instance.analyze.return_value = "LONG"
        mock_calc_size.return_value = 0.5
        mock_get_micro.return_value = 0.0
        mock_get_vol.return_value = 0.0
        mock_get_norm_atr.return_value = 0.01

        self.bot.llm_analyzer.get_deep_predator_reasoning.return_value = {
            "decision": "LONG", "confidence": 0.9, "reasoning": "Go long!"
        }
        self.bot.visual_cortex.analyze_pattern.return_value = {
            "pattern": "Bull Flag", "signal": "BULLISH", "signal_value": 1, "confidence": 0.8, "reasoning": "Up"
        }
        self.bot.sentiment_analyzer.get_fused_sentiment.return_value = {'fused_score': 0.8}

        # Act
        self.bot._run_analysis_cycle('bitcoin')

        # Assert
        # 1. Broker should NOT have been called
        self.bot.broker.place_order.assert_not_called()
        
        # 2. Pending trade should be set
        self.assertIsNotNone(self.bot.pending_trade)
        self.assertEqual(self.bot.pending_trade['decision'], 'LONG')

        # 3. Now simulate user confirmation (/yes)
        # We need to mock record_trade in src.main. Since it's global, mock_record (which patches src.main.record_trade) should work.
        self.bot._handle_telegram_command("/yes", [], "123")
        
        # 4. Now broker should have been called
        self.bot.broker.place_order.assert_called()
        mock_record.assert_called()
        self.assertIsNone(self.bot.pending_trade)

if __name__ == '__main__':
    unittest.main()