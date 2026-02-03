import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
from src.main import TiburonBot

class TestSensoryHealthCheck(unittest.TestCase):

    @patch('src.main.setup_logger')
    @patch('src.main.load_dotenv')
    @patch('src.main.ConfigManager')
    @patch('src.main.MexcBroker')
    @patch('src.main.initialize_database')
    @patch('src.main.SentimentAnalyzer')
    @patch('src.main.EchoAnalyzer')
    @patch('src.main.EcosystemAnalyzer')
    @patch('src.main.LLMAnalyzer')
    @patch('src.main.LiquidityAnalyzer')
    @patch('src.main.VisualCortex')
    def setUp(self, mock_vision, mock_liq, mock_llm, mock_eco, mock_echo, mock_sentiment, mock_db, mock_broker, mock_config, mock_dotenv, mock_logger):
        # Setup Bot
        self.mock_config_instance = MagicMock()
        self.mock_config_instance.get_database_path.return_value = 'tests/test_lair.db'
        self.mock_config_instance.get_microstructure_config.return_value = {}
        self.mock_config_instance.get_target_slugs.return_value = ['bitcoin']
        self.mock_config_instance.get_target_slug.return_value = 'bitcoin'
        self.mock_config_instance.get_mexc_symbol.return_value = 'BTCUSDT'
        self.mock_config_instance.get_bybit_symbol.return_value = 'BTCUSDT'
        self.mock_config_instance.get_trading_mode.return_value = 'swing'
        self.mock_config_instance.get_timeframes.return_value = {'primary': '1d', 'secondary': '1h'}
        self.mock_config_instance.get_atr_length.return_value = 14
        self.mock_config_instance.get_sma_periods.return_value = (50, 200)
        self.mock_config_instance.get_threshold_pct.return_value = 0.05
        self.mock_config_instance.get_weights_for_regime.return_value = {}
        self.mock_config_instance.get_strategy_config.return_value = {'name': 'ConfluenceStrategy'}
        self.mock_config_instance.get_sensory_health_threshold.return_value = 0.5 # Threshold 50%

        mock_config.return_value = self.mock_config_instance

        self.bot = TiburonBot()
        self.bot.liquidity_analyzers = {'bitcoin': MagicMock()} 
        self.mock_visual_cortex = self.bot.visual_cortex

        @patch('src.main.pd.read_sql_query')
        @patch('src.main.save_timeseries_data')
        @patch('src.main.get_all_metrics')
        @patch('src.main.get_funding_rate_history') 
        @patch('src.main.get_open_interest_history')
        @patch('src.main.get_mexc_candles')
        @patch('src.main.MarketDataContext')        
        @patch('src.main.detect_market_regime')     
        @patch('src.main.AnalysisEngine')
        @patch('src.main.analyze_derivatives_data') 
        @patch('src.main.get_derivatives_signal')
        @patch('src.main.analyze_onchain_data')
        @patch('src.main.get_onchain_signal')
        @patch('src.main.get_normalized_atr')
        @patch('src.main.get_volatility_signal')
        @patch('src.main.get_microstructure_signal')
        @patch('src.main.get_fear_and_greed_index')
        @patch('src.main.get_fear_greed_signal')
        def test_health_check_passes(self,
                                     mock_fng_sig, mock_fng_get,
                                     mock_micro, mock_vol_sig, mock_vol_get,
                                     mock_onchain_sig, mock_onchain_ana, mock_deriv_sig, mock_deriv_ana,
                                     mock_engine_cls, mock_regime, mock_context, mock_candles,
                                     mock_oi, mock_funding, mock_santiment, mock_save_db, mock_read_sql):
    
            # 1. Price (Valid)
            mock_candles.return_value = pd.DataFrame({'close': [100, 101], 'datetime': ['2023-01-01', '2023-01-02']})
            mock_read_sql.return_value = pd.DataFrame() # Return empty trade history
        # 2. Santiment (Valid)
        mock_santiment.return_value = {
            'ohlcv': [{'datetime': '2023-01-01T00:00:00Z', 'open': 100, 'high': 105, 'low': 95, 'close': 102, 'volume': 1000}],
            'sentiment': {'some': 'data'},
            'onchain': {'some': 'data'}
        }
        self.bot.sentiment_analyzer.get_fused_sentiment.return_value = {'fused_score': 0.5}

        # 3. Derivatives (Valid)
        mock_funding.return_value = [{'fundingRate': 0.01}]
        mock_oi.return_value = [{'openInterest': 1000}]
        
        # 4. Volatility (Valid)
        mock_vol_get.return_value = 1.0 # 1% NATR (Safe)
        mock_vol_sig.return_value = 1.0

        # 5. Market Context & Price
        mock_context_instance = mock_context.return_value
        mock_context_instance.get_current_price.return_value = 50000.0

        # 6. Other Signals
        mock_engine_instance = mock_engine_cls.return_value
        mock_engine_instance.get_technical_signal.return_value = 0.5
        mock_engine_instance.analyze.return_value = "NEUTRAL"
        mock_micro.return_value = 0.1
        
        # 7. Visual (Valid Mock)
        self.mock_visual_cortex.analyze_pattern.return_value = {
            "signal_value": 1.0, 
            "pattern": "Trend",
            "signal": "BULLISH",
            "reasoning": "Upward"
        }

        # 8. Sentiment
        self.bot.sentiment_analyzer.get_fused_sentiment.return_value = {'fused_score': 0.5}

        # Execute
        self.bot._run_analysis_cycle('bitcoin')

        # Assert: Engine.analyze SHOULD be called because health > 0.5
        mock_engine_instance.analyze.assert_called_once()

if __name__ == '__main__':
    unittest.main()