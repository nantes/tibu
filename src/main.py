import os
import time
import pandas as pd
import threading
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
import logging

# Local module imports
from src.config.manager import ConfigManager
from src.config.logger import setup_logger
from src.data_fetcher import get_all_metrics, get_latest_ohlcv
from src.derivatives.coinglass_fetcher import get_coinglass_derivatives_data
from src.data.price_fetcher import get_live_price
from src.database.manager import initialize_database, save_timeseries_data, update_latest_price
from src.data.context import MarketDataContext
from src.analysis import AnalysisEngine
from src.strategies import STRATEGY_MAP # Import the new strategy map
from src.derivatives.analyzer import analyze_derivatives_data
<<<<<<< HEAD
=======
from src.sentiment.news_analyzer import fetch_asset_news, get_vader_sentiment_score
from src.sentiment.twitter_fetcher import TwitterFetcher
>>>>>>> master
from src.signals.derivatives import get_derivatives_signal
from src.sentiment.news_analyzer import fetch_asset_news
from src.sentiment.twitter_fetcher import fetch_tweets_for_asset
from src.signals.sentiment import SentimentAnalyzer
from src.signals.echo import EchoAnalyzer
from src.signals.onchain import get_onchain_signal
from src.signals.microstructure import get_microstructure_signal
from src.onchain.analyzer import analyze_onchain_data
from src.volatility.analyzer import get_normalized_atr, get_volatility_signal
from src.broker.mexc_client import MexcBroker
from src.risk.position_sizer import calculate_position_size
from src.broker.position_manager import check_and_update_trades
from src.learning.optimizer import adjust_weights
from src.trade_recorder.recorder import record_trade
from src.trade_recorder.performance_analyzer import analyze_performance
from src.market_regime.detector import detect_market_regime

# Setup logger for this module
logger = logging.getLogger(__name__)

class TiburonBot:
    def __init__(self):
        """Initializes the bot, loading configuration and setting up components."""
        logger.debug("Executing TiburonBot.__init__...")
        setup_logger()
        load_dotenv()

        logger.info("Iniciando ConfigManager...")
        self.config_manager = ConfigManager()
        logger.info("ConfigManager listo.")

        # --- Pre-flight checks for critical configurations ---
        logger.info("Performing pre-flight checks for API keys...")
        if not self.config_manager.get_coinglass_api_key():
            logger.critical("CRITICAL: COINGLASS_API_KEY is not defined in the environment.")
            logger.critical("The derivatives sense ('Protocolo Avizor') cannot function without it.")
            logger.critical("Please add COINGLASS_API_KEY to your .env file and restart.")
            raise ValueError("Missing critical configuration: COINGLASS_API_KEY")
        logger.info("Coinglass API key found.")
        # --- End of pre-flight checks ---

        # Initialize Broker
        try:
            logger.info("Iniciando Broker...")
            self.broker = MexcBroker()
            logger.info("Broker listo.")
        except ValueError as e:
            logger.critical(f"Error al inicializar el broker: {e}")
            raise  # Re-raise to stop the bot from starting

        db_path = self.config_manager.get_database_path()
        logger.info("Iniciando DatabaseManager...")
        initialize_database(db_path)
        logger.info("DatabaseManager listo.")

        logger.info("Iniciando y cargando estado de SentimentAnalyzer...")
        self.sentiment_analyzer = SentimentAnalyzer()
        logger.info("SentimentAnalyzer listo.")

        logger.info("Iniciando TwitterFetcher...")
        self.twitter_fetcher = TwitterFetcher()
        logger.info("TwitterFetcher listo.")

        logger.info("Iniciando y cacheando firmas de EchoAnalyzer...")
        self.echo_analyzer = EchoAnalyzer(
            similarity_threshold=self.config_manager.get_echo_similarity_threshold()
        )
        logger.info("EchoAnalyzer listo.")

        # Heartbeat state
        self.state_lock = threading.Lock()
        self.status = "INICIALIZANDO"
        self.next_full_cycle_timestamp = time.time()
        self.next_light_cycle_timestamp = time.time()

        logger.debug("TiburonBot.__init__ completed.")

    def _heartbeat(self):
        """Logs the bot's state at regular intervals."""
        while True:
            try:
                with self.state_lock:
                    now = time.time()
                    time_to_full = max(0, self.next_full_cycle_timestamp - now)
                    time_to_light = max(0, self.next_light_cycle_timestamp - now)

                    full_cycle_min = round(time_to_full / 60)
                    light_cycle_min = round(time_to_light / 60)

                    status_line = f"Próximo ciclo completo en: {full_cycle_min} minutos. Próximo ciclo ligero en: {light_cycle_min} minutos."
                    logger.info(f"(heartbeat) - STATE: {self.status}. {status_line}")

                time.sleep(10) # Heartbeat every 10 seconds
            except Exception as e:
                logger.error(f"Error in heartbeat thread: {e}", exc_info=True)
                time.sleep(10) # Avoid rapid-fire error loops

    def run_light_cycle(self):
        """
        Runs a light cycle, fetching only the latest price data to keep the context fresh.
        """
        logger.debug("Executing TiburonBot.run_light_cycle...")
        target_slug = self.config_manager.get_target_slug()

        logger.debug(f"Fetching latest OHLCV for {target_slug}...")
        latest_ohlcv = get_latest_ohlcv(slug=target_slug)

        if not latest_ohlcv:
            logger.warning("Could not fetch latest OHLCV data for light cycle. Skipping.")
            return

        price_df = pd.DataFrame(latest_ohlcv)
        if price_df.empty:
            logger.warning("Latest OHLCV data is empty. Skipping light cycle.")
            return

        logger.debug("Updating market context with latest data...")
        # Get symbol for context instantiation
        asset_map = self.config_manager.get_symbol_mapping()
        symbol = asset_map.get(target_slug)
        if not symbol:
            logger.error(f"No symbol mapping found for slug {target_slug} in light cycle. Skipping.")
            return

        # Instantiate to fulfill directive, even if temporary
        _ = MarketDataContext(price_df, pair_symbol=symbol)
        logger.info("--- Ciclo ligero completado. El depredador sigue acechando. ---")
        logger.debug("TiburonBot.run_light_cycle completed successfully.")

    def _run_analysis_cycle(self):
        """
        Runs a single, complete analysis and trading cycle.
        """
        logger.debug("Executing TiburonBot._run_analysis_cycle...")
        target_slug = self.config_manager.get_target_slug()
        logger.info(f"--- Analyzing Asset: {target_slug} ---")

        logger.debug("Fetching all metrics...")
        santiment_data = get_all_metrics(slug=target_slug)
        if not santiment_data or not santiment_data.get('ohlcv'):
            logger.critical("Could not fetch critical data from Santiment (OHLCV). Skipping cycle.")
            return

        logger.debug("Fetching derivatives data from Coinglass...")
        coinglass_api_key = self.config_manager.get_coinglass_api_key()
        derivatives_data = get_coinglass_derivatives_data(symbol=target_slug, api_key=coinglass_api_key)
        if not derivatives_data or not derivatives_data.get('funding_rate') or not derivatives_data.get('open_interest'):
            logger.warning("Could not fetch derivatives data from Coinglass. Continuing without it.")
            # Ensure keys exist even if empty to prevent downstream errors
            derivatives_data = {'funding_rate': [], 'open_interest': []}

        # Merge data from all sources
        all_data = {**santiment_data, **derivatives_data}

        logger.debug("Creating market context...")
        price_df = pd.DataFrame(all_data.get('ohlcv', []))
        if price_df.empty:
            logger.critical("Price data is empty. Skipping cycle.")
            return

        # Get symbol for context and later use
        asset_map = self.config_manager.get_symbol_mapping()
        symbol = asset_map.get(target_slug)
        if not symbol:
            logger.error(f"No symbol mapping found for slug {target_slug}. Skipping trade.")
            return

        market_context = MarketDataContext(price_df, pair_symbol=symbol)
        logger.debug("Market context created.")

        logger.debug("Detecting market regime...")
        long_term_sma = self.config_manager.config.get('long_term_sma_period', 200)
        threshold_pct = self.config_manager.config.get('threshold_pct', 0.05)
        current_regime = detect_market_regime(market_context, long_term_sma, threshold_pct)
        logger.info(f"--- Detected Market Regime: {current_regime} ---")

        logger.debug("Analyzing all layers...")
        regime_weights = self.config_manager.get_weights_for_regime(regime=current_regime)

        # --- Dynamic Strategy Loading ---
        strategy_config = self.config_manager.get_strategy_config()
        strategy_name = strategy_config.get("name")
        strategy_params = strategy_config.get("params", {})

        strategy_class = STRATEGY_MAP.get(strategy_name)

        if not strategy_class:
            logger.critical(f"Strategy '{strategy_name}' not found in STRATEGY_MAP. Aborting.")
            return

        # Inject dependencies that are not in the config file
        strategy_params['weights'] = regime_weights
        strategy_params['echo_analyzer'] = self.echo_analyzer

        strategy_instance = strategy_class(**strategy_params)
        engine = AnalysisEngine(strategy=strategy_instance)
        # --- End of Dynamic Strategy Loading ---

        signals = {}

        logger.debug("Getting technical signal...")
        signals['technical'] = engine.get_technical_signal(market_context)
        logger.debug("Getting derivatives signal...")
        derivatives_metrics = analyze_derivatives_data(all_data)
        signals['derivatives'] = get_derivatives_signal(derivatives_metrics)

<<<<<<< HEAD
        logger.debug("Getting hypersonic sentiment signal...")
        # 1. Fetch data from both sources
        news_headlines = fetch_asset_news(target_slug)
        cashtag = f"${symbol.replace('USDT', '')}"
        tweet_texts = fetch_tweets_for_asset(cashtag)

        # 2. Get the fused sentiment signal
        sentiment_result = self.sentiment_analyzer.analyze_sentiment(
            news_headlines=news_headlines,
            tweet_texts=tweet_texts
=======
        logger.debug("Getting sentiment signal...")
        # 1. Get News Sentiment
        news = fetch_asset_news(target_slug)
        news_score = get_vader_sentiment_score(news)
        logger.info(f"News sentiment score: {news_score:.4f}")

        # 2. Get Twitter Sentiment
        target_cashtag = self.config_manager.get_target_cashtag()
        tweets = self.twitter_fetcher.fetch_tweets(target_cashtag)
        twitter_score = get_vader_sentiment_score(tweets)
        logger.info(f"Twitter sentiment score: {twitter_score:.4f}")

        # 3. Get Fused Sentiment Signal
        signals['sentiment'] = self.sentiment_analyzer.analyze_sentiment(
            news_score=news_score,
            twitter_score=twitter_score
>>>>>>> master
        )
        signals['sentiment'] = sentiment_result

        logger.debug("Persisting time-series data...")
<<<<<<< HEAD
        # Use the fused score for historical logging
        fused_vader_score = sentiment_result.get('fused_score', 0.0)
        if all_data: # symbol is guaranteed to exist from earlier check
            save_timeseries_data(symbol, all_data, fused_vader_score)
=======
        asset_map = self.config_manager.get_symbol_mapping()
        symbol = asset_map.get(target_slug)
        # We save the news score as the representative VADER score for historical continuity.
        if symbol and all_data:
            save_timeseries_data(symbol, all_data, news_score)
>>>>>>> master

        logger.debug("Getting on-chain signal...")
        onchain_metrics = analyze_onchain_data(all_data)
        signals['onchain'] = get_onchain_signal(onchain_metrics)

        logger.debug("Getting volatility signal...")
        min_volatility = self.config_manager.get_volatility_min_threshold()
        max_volatility = self.config_manager.get_volatility_max_threshold()
        normalized_atr = get_normalized_atr(market_context)
        signals['volatility'] = get_volatility_signal(normalized_atr, min_volatility, max_volatility)

        logger.debug("Getting microstructure signal...")
        signals['microstructure'] = get_microstructure_signal(market_context, self.config_manager.config)

        logger.debug("Analyzing signals for final decision...")
        final_decision = engine.analyze(signals)
        logger.info(f"--- TIBURON-01 FINAL DECISION: {final_decision} ---")

        if final_decision in ['LONG', 'SHORT']:
            self._execute_trade(final_decision, price_df, signals, current_regime)

        logger.debug("Managing open positions and learning...")
        current_price = price_df['close'].iloc[-1] if not price_df.empty else None
        if current_price:
            check_and_update_trades(current_price, self.config_manager)
            logger.debug("Refreshing EchoAnalyzer cache...")
            self.echo_analyzer.refresh_cache()

        analyze_performance()
        adjust_weights()
        logger.debug("TiburonBot._run_analysis_cycle completed successfully.")

    def _execute_trade(self, final_decision, price_df, signals, current_regime):
        logger.debug(f"Decision is {final_decision}. Preparing to execute trade.")
        entry_price = price_df['close'].iloc[-1] if not price_df.empty else None
        if not entry_price:
            logger.error("Could not determine entry price, skipping trade execution.")
            return

        stop_loss_pct = self.config_manager.get_stop_loss_pct()
        take_profit_pct = self.config_manager.get_take_profit_pct()
        stop_loss_price, take_profit_price = None, None

        if final_decision == 'LONG':
            if stop_loss_pct: stop_loss_price = entry_price * (1 - stop_loss_pct)
            if take_profit_pct: take_profit_price = entry_price * (1 + take_profit_pct)
        elif final_decision == 'SHORT':
            if stop_loss_pct: stop_loss_price = entry_price * (1 + stop_loss_pct)
            if take_profit_pct: take_profit_price = entry_price * (1 - take_profit_pct)

        target_slug = self.config_manager.get_target_slug()
        asset_map = self.config_manager.get_symbol_mapping()
        symbol = asset_map.get(target_slug)
        if not symbol:
            logger.error(f"No symbol mapping found for slug {target_slug}. Skipping trade.")
            return

        side = 'BUY' if final_decision == 'LONG' else 'SELL'
        logger.debug("Calculating position size...")
        usdt_balance = self.broker.get_usdt_balance()
        risk_pct = self.config_manager.get_risk_pct()
        quantity = 0

        if usdt_balance > 0 and stop_loss_price:
            quantity = calculate_position_size(
                account_balance_usdt=usdt_balance,
                risk_per_trade_pct=risk_pct,
                entry_price=entry_price,
                stop_loss_price=stop_loss_price,
                symbol=symbol
            )
            logger.info(f"Calculated position size: {quantity} {symbol.replace('USDT', '')}")
        else:
            logger.warning("Could not retrieve USDT balance or balance is zero. Cannot calculate position size.")

        if quantity > 0:
            if not self.config_manager.is_paper_trading_mode():
                logger.debug(f"Executing trade for {quantity} of {symbol}.")
                main_order = self.broker.place_order(symbol=symbol, side=side, order_type='MARKET', quantity=quantity)
                if main_order and 'orderId' in main_order:
                    if stop_loss_price:
                        sl_side = 'SELL' if final_decision == 'LONG' else 'BUY'
                        self.broker.place_sl_tp_order(symbol=symbol, side=sl_side, quantity=quantity, stop_price=stop_loss_price, order_type='STOP_LOSS_MARKET')
                    if take_profit_price:
                        tp_side = 'SELL' if final_decision == 'LONG' else 'BUY'
                        self.broker.place_sl_tp_order(symbol=symbol, side=tp_side, quantity=quantity, stop_price=take_profit_price, order_type='TAKE_PROFIT_MARKET')
            else:
                logger.info(f"PAPER TRADING MODE: Would place {side} order for {quantity} of {symbol}.")

            record_trade(final_decision, 'PENDING', entry_price, quantity, list(signals.values()), market_regime=current_regime)
        else:
            logger.info("Skipping trade due to zero quantity.")

    def run(self):
        """The main execution loop for the trading bot."""
        logger.debug("Executing TiburonBot.run...")

        # Start the heartbeat thread
        heartbeat_thread = threading.Thread(target=self._heartbeat, daemon=True)
        heartbeat_thread.start()
        logger.info("Heartbeat thread started.")

        try:
            logger.info("Inicialización completa. Entrando en el ciclo de caza principal...")

            full_interval = self.config_manager.get_full_cycle_interval()
            light_interval = self.config_manager.get_light_cycle_interval()
            light_enabled = self.config_manager.is_light_cycle_enabled()

            # Initialize timestamps to run the first cycle immediately.
            now = time.time()
            with self.state_lock:
                self.next_full_cycle_timestamp = now
                self.next_light_cycle_timestamp = now if light_enabled else float('inf')

            while True:
                try:
                    now = time.time()

                    time_to_full = max(0, self.next_full_cycle_timestamp - now)
                    time_to_light = float('inf')
                    if light_enabled:
                        time_to_light = max(0, self.next_light_cycle_timestamp - now)

                    sleep_duration = min(time_to_full, time_to_light)

                    if sleep_duration > 0:
                        with self.state_lock:
                            self.status = "ACECHANDO"
                        time.sleep(sleep_duration)

                    # After sleeping, check which cycle is due. Full cycle has priority.
                    now = time.time() # Refresh current time after sleep
                    if now >= self.next_full_cycle_timestamp:
                        with self.state_lock:
                            self.status = "CAZANDO (CICLO COMPLETO)"
                        logger.info(f"--- TIBURON-01: STARTING NEW ANALYSIS CYCLE ({time.ctime()}) ---")
                        self._run_analysis_cycle()
                        with self.state_lock:
                            self.next_full_cycle_timestamp = time.time() + full_interval
                        logger.info(f"--- FULL CYCLE COMPLETE. ---")

                    elif light_enabled and now >= self.next_light_cycle_timestamp:
                        with self.state_lock:
                            self.status = "ACECHANDO (CICLO LIGERO)"
                        self.run_light_cycle() # This method logs its own completion
                        with self.state_lock:
                            self.next_light_cycle_timestamp = time.time() + light_interval

                except Exception as e:
                    with self.state_lock:
                        self.status = "ERROR CRÍTICO"
                    logger.critical(f"FATAL ERROR occurred during analysis cycle: {e}", exc_info=True)
                    time.sleep(60) # Cooldown period after a fatal error
        finally:
            with self.state_lock:
                self.status = "APAGANDO"
            logger.info("--- TIBURON-01 SHUTTING DOWN. SAVING STATE. ---")
            self.sentiment_analyzer.save_state()
        logger.debug("TiburonBot.run completed.")

if __name__ == "__main__":
    bot = TiburonBot()
    bot.run()
