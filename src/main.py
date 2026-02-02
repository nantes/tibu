import os
import time
import pandas as pd
import threading
import uuid
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from pathlib import Path
import logging

# --- SISTEMA RESPIRATORIO AUTÓNOMO ---
# La cría ahora busca su identidad en su propia guarida, de forma explícita.
# Esto elimina toda ambigüedad ambiental.
try:
    dotenv_path = Path(__file__).resolve().parent.parent / '.env'
    if dotenv_path.is_file():
        load_dotenv(dotenv_path=dotenv_path)
except Exception as e:
    # Log critical failure if .env loading fails, but don't print autopsy to console
    logging.critical(f"Error catastrófico al cargar el archivo .env: {e}", exc_info=True)
    # The bot will fail later on broker init, which is the desired behavior.
# --- FIN DEL SISTEMA RESPIRATORIO ---

# Local module imports
from src.config.manager import ConfigManager
from src.config.logger import setup_logger
from src.data.santiment_fetcher import get_all_metrics, get_latest_ohlcv, get_batch_metrics
from src.derivatives.bybit_fetcher import get_funding_rate_history, get_open_interest_history
from src.data.price_fetcher import get_live_price
from src.data.mexc_fetcher import get_mexc_candles
from src.database.manager import initialize_database, save_timeseries_data, update_latest_price, save_llm_analysis_log
from src.data.context import MarketDataContext
from src.analysis import AnalysisEngine
from src.strategies import STRATEGY_MAP
from src.derivatives.analyzer import analyze_derivatives_data
from src.signals.derivatives import get_derivatives_signal
from src.sentiment.analyzer import SentimentAnalyzer
from src.signals.echo import EchoAnalyzer
from src.correlation.analyzer import EcosystemAnalyzer
from src.signals.onchain import get_onchain_signal
from src.signals.microstructure import get_microstructure_signal
from src.microstructure.analyzer import LiquidityAnalyzer
from src.signals.vision import get_vision_signal
from src.signals.satellite import SatelliteAnalyzer
from src.signals.whale_alert import WhaleAlertAnalyzer
from src.signals.llm_analysis import LLMAnalyzer
from src.fear_greed.fetcher import get_fear_and_greed_index, get_fear_and_greed_history
from src.signals.fear_greed import get_fear_greed_signal
from src.onchain.analyzer import analyze_onchain_data
from src.volatility.analyzer import get_normalized_atr, get_volatility_signal
from src.broker.mexc_client import MexcBroker
from src.risk.position_sizer import calculate_position_size
from src.broker.position_manager import check_and_update_trades
from src.learning.meta_agent import MetaAgent
from src.trade_recorder.recorder import record_trade
from src.trade_recorder.performance_analyzer import analyze_performance, update_kpi_file
from src.market_regime.detector import detect_market_regime
from src.utils.performance_monitor import PerformanceMonitor
from src.notification.telegram_bot import TelegramBot
from src.notification.discord_bot import DiscordBot
from src.utils.neural import process_neural_link

# Setup logger for this module
# Logger setup must happen AFTER loading .env in case of log level config
setup_logger()
logger = logging.getLogger(__name__)

class TiburonBot:
    def __init__(self):
        """Initializes the bot, loading configuration and setting up components."""
        logger.debug("Executing TiburonBot.__init__...")

        logger.info("Iniciando ConfigManager...")
        self.config_manager = ConfigManager()
        logger.info("ConfigManager listo.")

        logger.info("Pre-flight checks complete.")

        # --- LÓGICA DE SELECCIÓN DE TERRENO DE CAZA ---
        self.broker = None
        if self.config_manager.is_simulation_mode():
            logger.info("MODO SIMULACIÓN ACTIVADO. Iniciando SimulationBroker...")
            from src.broker.simulation_broker import SimulationBroker
            self.broker = SimulationBroker()
            logger.info("SimulationBroker listo. Cazando en el océano fantasma.")
        elif not self.config_manager.is_paper_trading_mode():
            try:
                logger.info("MODO DE CAZA REAL ACTIVADO. Iniciando MexcBroker...")
                self.broker = MexcBroker()
                logger.info("MexcBroker listo. La caza es real.")
            except ValueError as e:
                logger.critical(f"Error al inicializar el broker real: {e}")
                raise
        else:
            logger.info("MODO SOMBRA (PAPER TRADING) ACTIVADO. El broker no será inicializado.")
        # --- FIN DE LA LÓGICA ---

        db_path = self.config_manager.get_database_path()
        logger.info("Iniciando DatabaseManager...")
        initialize_database(db_path)
        logger.info("DatabaseManager listo.")

        logger.info("Iniciando LLMAnalyzer (Cerebro Profundo)...")
        llm_config = self.config_manager.get_llm_config()
        self.llm_analyzer = LLMAnalyzer(model=llm_config.get("model", "llama3"))
        if os.path.exists("NEURAL_LINK.md"):
            logger.info("⚡ NEURAL LINK ESTABLISHED: Conectado con el operador humano.")
            process_neural_link(self.llm_analyzer, context_data={'status': 'SYSTEM ONLINE', 'message': 'Neural Link Initialized'})
        else:
            logger.warning("⚠️ NEURAL LINK OFFLINE: No se detectó NEURAL_LINK.md.")
        logger.info("LLMAnalyzer listo.")

        logger.info("Iniciando y cargando estado de SentimentAnalyzer...")
        self.sentiment_analyzer = SentimentAnalyzer(llm_analyzer=self.llm_analyzer)
        logger.info("SentimentAnalyzer listo.")

        logger.info("Iniciando y cacheando firmas de EchoAnalyzer...")
        self.echo_analyzer = EchoAnalyzer(
            similarity_threshold=self.config_manager.get_echo_similarity_threshold()
        )
        logger.info("EchoAnalyzer listo.")

        logger.info("Iniciando EcosystemAnalyzer...")
        self.ecosystem_analyzer = EcosystemAnalyzer()
        logger.info("EcosystemAnalyzer listo.")

        logger.info("Iniciando SatelliteAnalyzer (The Satellite)...")
        sat_config = self.config_manager.get_config_value("satellite", {})
        self.satellite_analyzer = SatelliteAnalyzer(
            fetch_interval_seconds=sat_config.get("fetch_interval_seconds", 14400),
            z_score_threshold=sat_config.get("z_score_threshold", 2.0)
        )
        logger.info("SatelliteAnalyzer listo.")

        logger.info("Iniciando WhaleAlertAnalyzer...")
        whale_config = self.config_manager.get_whale_alert_config()
        self.whale_alert_analyzer = WhaleAlertAnalyzer(
            min_value_usd=whale_config.get("min_value_usd", 500000),
            fetch_interval_seconds=whale_config.get("fetch_interval_seconds", 3600),
            shadow_threshold=whale_config.get("shadow_threshold", 3.0),
            volatility_sensitivity=whale_config.get("volatility_sensitivity", 0.5)
        )
        logger.info("WhaleAlertAnalyzer listo.")

        logger.info("Iniciando LiquidityAnalyzers (Abyssal Vision) para múltiples activos...")
        micro_config = self.config_manager.get_microstructure_config()
        self.liquidity_analyzers = {}
        target_slugs = self.config_manager.get_target_slugs()

        for slug in target_slugs:
            logger.info(f"  - Inicializando LiquidityAnalyzer para {slug}...")
            self.liquidity_analyzers[slug] = LiquidityAnalyzer(
                std_dev_multiplier=micro_config.get('std_dev_multiplier', 2.5),
                proximity_percent=micro_config.get('proximity_percent', 0.05),
                voi_change_threshold=micro_config.get('voi_change_threshold', 0.05)
            )
        logger.info(f"LiquidityAnalyzers listos para {len(self.liquidity_analyzers)} activos.")

        logger.info("Iniciando PerformanceMonitor...")
        self.performance_monitor = PerformanceMonitor()
        logger.info("PerformanceMonitor listo.")

        logger.info("Iniciando Meta-Agent (Gestor de Roles)...")
        self.meta_agent = MetaAgent(config_manager=self.config_manager)
        logger.info("Meta-Agent listo.")

        logger.info("Iniciando Sistema de Notificaciones (Telegram)...")
        telegram_config = self.config_manager.get_telegram_config()
        self.telegram_bot = TelegramBot(
            token=telegram_config.get("bot_token"),
            chat_id=telegram_config.get("chat_id"),
            enabled=telegram_config.get("enabled", False)
        )

        logger.info("Iniciando Sistema de Notificaciones (Discord)...")
        discord_config = self.config_manager.get_discord_config()
        self.discord_bot = DiscordBot(
            webhook_url=discord_config.get("webhook_url"),
            enabled=discord_config.get("enabled", False)
        )

        self.state_lock = threading.Lock()
        self.shutdown_event = threading.Event()
        self.wake_event = threading.Event()
        self.status = "INICIALIZANDO"
        self.next_full_cycle_timestamp = time.time()
        self.next_light_cycle_timestamp = time.time()

        logger.debug("TiburonBot.__init__ completed.")

    def _heartbeat(self):
        """Logs the bot's state at regular intervals."""
        while not self.shutdown_event.is_set():
            try:
                with self.state_lock:
                    now = time.time()
                    time_to_full = max(0, self.next_full_cycle_timestamp - now)
                    time_to_light = max(0, self.next_light_cycle_timestamp - now)

                    if self.status == "CAZANDO (CICLO COMPLETO)":
                        status_line = "Cacería en curso."
                    else:
                        full_cycle_min = round(time_to_full / 60)
                        light_cycle_min = "N/A"
                        if time_to_light != float('inf'):
                             light_cycle_min = round(time_to_light / 60)
                        status_line = f"Próximo ciclo completo en: {full_cycle_min} minutos. Próximo ciclo ligero en: {light_cycle_min} minutos."
                    logger.info(f"(heartbeat) - STATE: {self.status}. {status_line}")

                time.sleep(10)
            except Exception as e:
                logger.error(f"Error in heartbeat thread: {e}", exc_info=True)
                time.sleep(10)

    def _send_notification(self, message: str):
        """Sends notification to all enabled channels."""
        if self.telegram_bot:
            self.telegram_bot.send_message(message)
        if self.discord_bot:
            self.discord_bot.send_message(message)

    def _handle_telegram_command(self, command: str, args: list, chat_id: str):
        """Maneja comandos recibidos vía Telegram."""
        try:
            if command == "/status":
                with self.state_lock:
                    status = self.status
                    next_full_min = round(max(0, self.next_full_cycle_timestamp - time.time()) / 60)

                msg = f"🦈 **TIBURÓN STATUS** 🦈\n\n" \
                      f"State: {status}\n" \
                      f"Next Hunt: {next_full_min} min"
                self.telegram_bot.send_message(msg)

            elif command == "/force":
                logger.info("Comando /force recibido. Forzando ciclo de análisis...")
                self.telegram_bot.send_message("⚡ Forcing analysis cycle...")
                with self.state_lock:
                    self.next_full_cycle_timestamp = time.time()
                self.wake_event.set()

            elif command == "/stop":
                logger.warning("Comando /stop recibido. Iniciando apagado seguro...")
                self.telegram_bot.send_message("🛑 Stopping TIBURÓN-01...")
                self.shutdown_event.set()
                self.wake_event.set() # Despertar para salir

            elif command == "/ping":
                self.telegram_bot.send_message("Pong 🏓")

        except Exception as e:
            logger.error(f"Error handling command {command}: {e}")
            self.telegram_bot.send_message(f"⚠️ Error executing command: {e}")

    def run_light_cycle(self):
        """
        Runs a light cycle for all target assets, fetching only the latest price data to keep the context fresh.
        """
        logger.debug("Executing TiburonBot.run_light_cycle...")
        target_slugs = self.config_manager.get_target_slugs()

        for target_slug in target_slugs:
            logger.debug(f"Fetching latest OHLCV for {target_slug}...")
            latest_ohlcv = get_latest_ohlcv(slug=target_slug)

            if not latest_ohlcv:
                logger.warning(f"Could not fetch latest OHLCV data for {target_slug} in light cycle. Skipping.")
                continue

            price_df = pd.DataFrame(latest_ohlcv)
            if price_df.empty:
                logger.warning(f"Latest OHLCV data for {target_slug} is empty. Skipping light cycle.")
                continue

            logger.debug(f"Updating market context for {target_slug}...")
            mexc_symbol = self.config_manager.get_mexc_symbol(target_slug)
            if not mexc_symbol:
                logger.error(f"No MEXC symbol mapping found for slug {target_slug} in light cycle. Skipping.")
                continue

            # Bolt Optimization: Skip indicator precomputation in light cycle
            _ = MarketDataContext(price_df, pair_symbol=mexc_symbol, precompute=False, atr_length=self.config_manager.get_atr_length())

            # Bolt Optimization: Persist the latest price to the database
            try:
                latest_price = price_df['close'].iloc[-1]
                # Convert Santiment datetime string to unix timestamp
                latest_timestamp = int(pd.to_datetime(price_df['datetime'].iloc[-1]).timestamp())
                update_latest_price(latest_timestamp, mexc_symbol, latest_price)
                logger.info(f"⚡ Bolt: Price {latest_price} for {mexc_symbol} persisted to DB during Light Cycle.")
            except Exception as e:
                logger.error(f"Error persisting price in light cycle for {target_slug}: {e}")

        logger.info("--- Ciclo ligero completado. El depredador sigue acechando. ---")
        logger.debug("TiburonBot.run_light_cycle completed successfully.")

    def _run_analysis_cycle(self, target_slug: str, pre_fetched_data: dict = None, fear_greed_history: list = None) -> bool:
        """
        Runs a single, complete analysis and trading cycle for a specific asset.
        Returns:
            bool: True if analysis completed successfully (or was benignly skipped), False if a critical failure occurred.
        """
        self.performance_monitor.start_timer(f"analysis_{target_slug}")
        logger.debug(f"Executing TiburonBot._run_analysis_cycle for {target_slug}...")
        logger.info(f"--- Analyzing Asset: {target_slug} ---")

        logger.debug("Fetching all metrics...")

        if pre_fetched_data:
            santiment_data = pre_fetched_data
        else:
            santiment_data = get_all_metrics(slug=target_slug)

        # Check santiment data only if in SWING mode, or make it optional for INTRADAY
        # For now, we assume Santiment is still needed for sentiment/onchain context in all modes
        if not santiment_data:
             logger.warning("Could not fetch Santiment data. Sentiment/Onchain signals might be weak.")
             santiment_data = {}

        logger.debug("Fetching derivatives data from Bybit...")
        bybit_symbol = self.config_manager.get_bybit_symbol(target_slug)

        try:
            funding_rate_history = get_funding_rate_history(symbol=bybit_symbol)
            open_interest_history = get_open_interest_history(symbol=bybit_symbol)
        except Exception as e:
            logger.warning(f"Could not fetch derivatives data after retries: {e}. Continuing without them.")
            funding_rate_history = []
            open_interest_history = []

        derivatives_data = {
            'funding_rate': funding_rate_history,
            'open_interest': open_interest_history
        }

        all_data = {**santiment_data, **derivatives_data}

        # --- MULTI-TIMEFRAME DATA GATHERING ---
        mexc_symbol = self.config_manager.get_mexc_symbol(target_slug)
        if not mexc_symbol:
            logger.error(f"No MEXC symbol mapping found for slug {target_slug}. Skipping trade.")
            return False

        trading_mode = self.config_manager.get_trading_mode()
        timeframes = self.config_manager.get_timeframes()
        logger.info(f"Operating in {trading_mode.upper()} mode. Timeframes: {timeframes}")

        primary_tf = timeframes.get("primary", "1d")
        secondary_tf = timeframes.get("secondary", "1h")

        # Prepare DataFrames
        primary_df = pd.DataFrame()
        secondary_df = pd.DataFrame()

        # Fetch Primary Data
        if primary_tf == "1d":
            # Use Santiment as source for 1d to keep compatibility with existing indicators
            primary_df = pd.DataFrame(all_data.get('ohlcv', []))
        else:
             # Use MEXC for 1h/15m as primary
             primary_df = get_mexc_candles(symbol=mexc_symbol, interval=primary_tf)

        # Fetch Secondary Data (Likely MEXC)
        if secondary_tf == "1h" or secondary_tf == "15m":
            secondary_df = get_mexc_candles(symbol=mexc_symbol, interval=secondary_tf)
        else:
            # Fallback or other logic if needed
            pass

        if primary_df.empty:
            logger.critical("Primary Price data is empty. Skipping cycle.")
            return False

        logger.debug("Creating market context...")
        market_context = MarketDataContext(
            price_df=primary_df,
            pair_symbol=mexc_symbol,
            atr_length=self.config_manager.get_atr_length(),
            secondary_df=secondary_df
        )
        logger.debug("Market context created.")

        logger.debug("Detecting market regime...")
        short_term_sma, long_term_sma = self.config_manager.get_sma_periods()
        threshold_pct = self.config_manager.get_threshold_pct()
        current_regime = detect_market_regime(market_context, long_term_sma, threshold_pct)
        logger.info(f"--- Detected Market Regime: {current_regime} ---")

        logger.debug("Analyzing all layers...")
        regime_weights = self.config_manager.get_weights_for_regime(regime=current_regime)
        optimized_params = self.config_manager.get_optimized_parameters(regime=current_regime)

        strategy_config = self.config_manager.get_strategy_config()
        strategy_name = strategy_config.get("name")
        strategy_params = strategy_config.get("params", {})
        strategy_class = STRATEGY_MAP.get(strategy_name)

        if not strategy_class:
            logger.critical(f"Strategy '{strategy_name}' not found in STRATEGY_MAP. Aborting.")
            return False

        # Merge optimized parameters (e.g. secondary_rsi_overbought) into strategy params
        strategy_params.update(optimized_params)

        strategy_params['weights'] = regime_weights
        strategy_params['echo_analyzer'] = self.echo_analyzer
        strategy_params['ecosystem_analyzer'] = self.ecosystem_analyzer
        strategy_params['fng_aggression_factor'] = self.config_manager.get_fng_aggression_factor()

        strategy_instance = strategy_class(**strategy_params)
        engine = AnalysisEngine(strategy=strategy_instance)

        signals = {}
        # Pass optimized parameters to technical signal generation (e.g. rsi_len)
        signals['technical'] = engine.get_technical_signal(market_context, params=optimized_params)
        derivatives_metrics = analyze_derivatives_data(all_data)
        signals['derivatives'] = get_derivatives_signal(derivatives_metrics)
        
        raw_sentiment_signal = self.sentiment_analyzer.get_fused_sentiment(
            asset_slug=target_slug,
            asset_cashtag=self.config_manager.get_target_cashtag(),
            stocktwits_symbol=self.config_manager.get_stocktwits_symbol(target_slug)
        )
        
        # Mantenemos la estructura completa del sentimiento para que la estrategia pueda detectar el modo frenesí.
        signals['sentiment'] = raw_sentiment_signal

        if mexc_symbol and all_data:
            # Para la serie temporal en la DB, extraemos el score numérico (fused_score).
            fused_sentiment_score = raw_sentiment_signal.get('fused_score', 0.0) if isinstance(raw_sentiment_signal, dict) else raw_sentiment_signal
            # NOTE: DB logging might need adjustment if all_data doesn't exactly match Santiment structure in Intraday mode
            # But we keep it as is for now since Santiment data is still fetched.
            save_timeseries_data(mexc_symbol, all_data, fused_sentiment_score, fear_greed_history=fear_greed_history)
        
        onchain_metrics = analyze_onchain_data(all_data)
        signals['onchain'] = get_onchain_signal(onchain_metrics)
        
        # Use optimized parameters for volatility if available, else config defaults
        min_volatility = optimized_params.get('volatility_min_threshold', self.config_manager.get_volatility_min_threshold())
        max_volatility = optimized_params.get('volatility_max_threshold', self.config_manager.get_volatility_max_threshold())
        normalized_atr = get_normalized_atr(market_context)
        signals['volatility'] = get_volatility_signal(normalized_atr, min_volatility, max_volatility)
        
        # Pass the persisted liquidity analyzer instance (for this asset) to the signal generator
        analyzer_instance = self.liquidity_analyzers.get(target_slug)
        if analyzer_instance:
             signals['microstructure'] = get_microstructure_signal(market_context, analyzer_instance)
        else:
             logger.warning(f"No LiquidityAnalyzer found for {target_slug}. Skipping microstructure.")
             signals['microstructure'] = 0

        # Generate Ecosystem Signal (now including Macro Assets)
        signals['ecosystem'] = self.ecosystem_analyzer.generate_signal(target_slug)

        # Generate Satellite Signal (Google Trends)
        signals['satellite'] = self.satellite_analyzer.get_satellite_signal(target_slug)

        # Generate Whale Alert Signal (passing volatility for dynamic threshold)
        whale_shadow_threshold = optimized_params.get('whale_shadow_threshold')
        whale_vol_sensitivity = optimized_params.get('whale_volatility_sensitivity')

        signals['whale_alert'] = self.whale_alert_analyzer.get_signal(
            target_slug,
            volatility=normalized_atr,
            shadow_threshold=whale_shadow_threshold,
            volatility_sensitivity=whale_vol_sensitivity
        )

        # --- NUEVOS SENTIDOS: VISIÓN Y CEREBRO PROFUNDO ---
        signals['vision'] = get_vision_signal(market_context)

        # Generate Session ID for this analysis cycle
        session_id = str(uuid.uuid4())

        llm_config = self.config_manager.get_llm_config()
        if llm_config.get("enabled", True):
            llm_context = {
                "asset": target_slug,
                "regime": current_regime,
                "price": market_context.get_current_price(),
                "technical_signal": signals['technical'],
                "sentiment_score": raw_sentiment_signal.get('fused_score', 0.0) if isinstance(raw_sentiment_signal, dict) else raw_sentiment_signal,
                "frenzy_mode": raw_sentiment_signal.get('frenzy_mode_active', False) if isinstance(raw_sentiment_signal, dict) else False,
                "funding_rate": funding_rate_history[-1].get('fundingRate') if funding_rate_history else "N/A",
                "open_interest": open_interest_history[-1].get('openInterest') if open_interest_history else "N/A",
                "onchain_signal": signals['onchain'],
                "vision_patterns": signals['vision']
            }
            llm_result = self.llm_analyzer.get_llm_signal(llm_context)

            # Save LLM Trace to DB
            trace = llm_result.pop('trace', [])
            save_llm_analysis_log(session_id, mexc_symbol, trace)

            # Map decision to numeric signal for the strategy
            llm_signal_map = {"LONG": 1, "SHORT": -1, "NEUTRAL": 0}
            signals['llm'] = llm_signal_map.get(llm_result.get("decision"), 0)
        else:
            signals['llm'] = 0

        logger.debug("Fetching and processing Fear & Greed signal...")
        try:
            fng_value = get_fear_and_greed_index()
        except Exception as e:
            logger.warning(f"Could not fetch Fear & Greed index after retries: {e}. Using neutral.")
            fng_value = None
        signals['fear_greed'] = get_fear_greed_signal(fng_value)

        # --- SENSORY HEALTH CHECK (Protocolo de Salud Sensorial) ---
        # Verificamos si los sentidos están funcionando antes de atacar.
        # Si el depredador está ciego o sordo, no debe cazar.
        active_sensors = 0
        total_sensors = 6  # Price, Sentiment, Derivatives, Onchain, Microstructure, F&G

        # 1. Price (Visual - Critical)
        if not primary_df.empty:
            active_sensors += 1

        # 2. Sentiment (Auditory)
        if santiment_data and ('sentiment' in santiment_data or 'social_volume' in santiment_data):
            active_sensors += 1

        # 3. Derivatives (Lateral Line)
        if funding_rate_history and open_interest_history:
            active_sensors += 1

        # 4. On-chain (Smell)
        if santiment_data and 'onchain' in santiment_data:
             active_sensors += 1

        # 5. Microstructure (Abyssal Vision)
        if analyzer_instance:
            active_sensors += 1

        # 6. Fear & Greed (Ambience)
        if fng_value is not None:
            active_sensors += 1

        health_score = active_sensors / total_sensors
        health_threshold = self.config_manager.get_sensory_health_threshold()
        
        logger.info(f"Sensory Health Score for {target_slug}: {health_score:.2f} ({active_sensors}/{total_sensors} sensors active). Threshold: {health_threshold}")

        if health_score < health_threshold:
            logger.warning(f"⛔ SENSORY HEALTH CRITICAL ({health_score:.2f} < {health_threshold}). Aborting hunt for {target_slug} to prevent zombie trading.")
            return False

        # Inject Market Regime into signals for Context-Aware Echo Sense
        signals['market_regime'] = current_regime

        # Pass market_context to analyze for multi-timeframe checks
        final_decision = engine.analyze(signals, market_context=market_context)
        logger.info(f"--- TIBURON-01 FINAL DECISION: {final_decision} ---")

        if final_decision in ['LONG', 'SHORT']:
            self._execute_trade(final_decision, market_context.price_df, signals, current_regime, target_slug, optimized_params, session_id)

        current_price = market_context.get_current_price()
        if current_price:
            # Pass symbol to filter checks
            trades_updated = check_and_update_trades(current_price, self.config_manager, symbol=mexc_symbol)
            if trades_updated:
                logger.info(f"Trades updated for {target_slug}. Refreshing EchoAnalyzer cache.")
                self.echo_analyzer.refresh_cache()

        # Removed global tasks from per-asset loop: analyze_performance() and adjust_weights()
        duration = self.performance_monitor.stop_timer(f"analysis_{target_slug}")
        self.performance_monitor.log_performance(f"Asset Analysis ({target_slug})", duration)
        logger.debug(f"TiburonBot._run_analysis_cycle for {target_slug} completed successfully.")
        return True

    def _execute_trade(self, final_decision, price_df, signals, current_regime, target_slug, optimized_params=None, session_id=None):
        logger.debug(f"Decision is {final_decision} for {target_slug}. Preparing to execute trade.")
        if optimized_params is None:
             optimized_params = {}
        entry_price = price_df['close'].iloc[-1] if not price_df.empty else None
        if not entry_price:
            logger.error("Could not determine entry price, skipping trade execution.")
            return

        stop_loss_price, take_profit_price = None, None

        # --- GESTIÓN DE RIESGO DINÁMICA (ATR) ---
        if self.config_manager.use_dynamic_risk():
            # Intentamos obtener el ATR del contexto del mercado
            atr_len = self.config_manager.get_atr_length()
            atr_col = f'ATRr_{atr_len}'
            # Check if column exists (case insensitive)
            cols = [c for c in price_df.columns if c.lower() == atr_col.lower()]
            if cols:
                atr_col = cols[0]
                atr_value = price_df[atr_col].iloc[-1]
                if not pd.isna(atr_value) and atr_value > 0:
                    sl_mult = optimized_params.get('sl_atr_multiplier', self.config_manager.get_sl_atr_multiplier())
                    tp_mult = optimized_params.get('tp_atr_multiplier', self.config_manager.get_tp_atr_multiplier())

                    if final_decision == 'LONG':
                        stop_loss_price = entry_price - (atr_value * sl_mult)
                        take_profit_price = entry_price + (atr_value * tp_mult)
                    else:
                        stop_loss_price = entry_price + (atr_value * sl_mult)
                        take_profit_price = entry_price - (atr_value * tp_mult)

                    logger.info(f"Riesgo Dinámico Activado (ATR): SL={stop_loss_price:.2f}, TP={take_profit_price:.2f} (ATR={atr_value:.2f})")
                else:
                     logger.warning(f"ATR value is invalid ({atr_value}). Falling back to fixed percentage risk.")

        # Fallback a porcentaje fijo si el riesgo dinámico falló o está desactivado
        if not stop_loss_price:
            stop_loss_pct = self.config_manager.get_stop_loss_pct()
            take_profit_pct = self.config_manager.get_take_profit_pct()
            if final_decision == 'LONG':
                if stop_loss_pct: stop_loss_price = entry_price * (1 - stop_loss_pct)
                if take_profit_pct: take_profit_price = entry_price * (1 + take_profit_pct)
            elif final_decision == 'SHORT':
                if stop_loss_pct: stop_loss_price = entry_price * (1 + stop_loss_pct)
                if take_profit_pct: take_profit_price = entry_price * (1 - take_profit_pct)

        # target_slug passed as argument
        mexc_symbol = self.config_manager.get_mexc_symbol(target_slug)
        if not mexc_symbol:
            logger.error(f"No MEXC symbol mapping found for slug {target_slug}. Skipping trade.")
            return

        side = 'BUY' if final_decision == 'LONG' else 'SELL'
        logger.debug("Calculating position size...")

        usdt_balance = 0.0
        if self.config_manager.is_paper_trading_mode():
            usdt_balance = 10000.0  # Simulate balance for paper trading
        elif self.broker:
            usdt_balance = self.broker.get_usdt_balance()

        risk_pct = self.config_manager.get_risk_pct()
        quantity = 0

        if usdt_balance > 0 and stop_loss_price:
            quantity = calculate_position_size(
                account_balance_usdt=usdt_balance,
                risk_per_trade_pct=risk_pct,
                entry_price=entry_price,
                stop_loss_price=stop_loss_price,
                symbol=mexc_symbol
            )
            logger.info(f"Calculated position size: {quantity} {mexc_symbol.replace('USDT', '')}")

            # --- INSTINTO DE LA MORDIDA MÍNIMA ---
            # La presa debe tener un tamaño mínimo para justificar el ataque.
            # No gastaremos energía en presas que no valen la pena.
            order_value_usdt = quantity * entry_price
            min_order_value = 1.0  # MEXC minimum order value is ~1 USDT
            if order_value_usdt < min_order_value:
                logger.warning(
                    f"Apetito insuficiente. El valor total de la orden ({order_value_usdt:.4f} USDT) "
                    f"está por debajo del mínimo de {min_order_value} USDT. La presa no será atacada."
                )
                quantity = 0
            # --- FIN DEL INSTINTO ---

        else:
            logger.warning("Could not retrieve USDT balance or balance is zero. Cannot calculate position size.")

        if quantity > 0:
            if self.broker:
                logger.debug(f"Executing trade for {quantity} of {mexc_symbol}.")
                main_order = self.broker.place_order(symbol=mexc_symbol, side=side, order_type='MARKET', quantity=quantity, price=entry_price)
                if main_order and 'orderId' in main_order:
                    if stop_loss_price:
                        sl_side = 'SELL' if final_decision == 'LONG' else 'BUY'
                        self.broker.place_sl_tp_order(symbol=mexc_symbol, side=sl_side, quantity=quantity, stop_price=stop_loss_price, order_type='STOP_LOSS_MARKET')
                    if take_profit_price:
                        tp_side = 'SELL' if final_decision == 'LONG' else 'BUY'
                        self.broker.place_sl_tp_order(symbol=mexc_symbol, side=tp_side, quantity=quantity, stop_price=take_profit_price, order_type='TAKE_PROFIT_MARKET')

            else:
                logger.info(f"PAPER TRADING MODE: Would place {side} order for {quantity} of {mexc_symbol}.")

            record_trade(final_decision, 'PENDING', entry_price, quantity, signals, market_regime=current_regime, symbol=mexc_symbol, session_id=session_id)

            # Notify Trade Execution (After Persistence)
            prefix = "🦈 **TIBURÓN ATTACK** 🦈" if self.broker else "📝 **TIBURÓN PAPER TRADE** 📝"
            msg = f"{prefix}\n\n" \
                  f"Action: **{final_decision}**\n" \
                  f"Asset: {mexc_symbol}\n" \
                  f"Entry: {entry_price:.4f}\n" \
                  f"Size: {quantity}\n" \
                  f"Regime: {current_regime}"
            self._send_notification(msg)
        else:
            logger.info("Skipping trade due to zero quantity.")

    def run(self):
        """The main execution loop for the trading bot."""
        logger.debug("Executing TiburonBot.run...")

        heartbeat_thread = threading.Thread(target=self._heartbeat, daemon=True)
        heartbeat_thread.start()
        logger.info("Heartbeat thread started.")

        # Iniciar Polling de Telegram si está habilitado
        if self.telegram_bot and self.telegram_bot.enabled:
            logger.info("Activando escucha de comandos de Telegram...")
            self.telegram_bot.start_polling(self._handle_telegram_command)

        try:
            logger.info("Inicialización completa. Entrando en el ciclo de caza principal...")

            full_interval = self.config_manager.get_full_cycle_interval()
            light_interval = self.config_manager.get_light_cycle_interval()
            light_enabled = self.config_manager.is_light_cycle_enabled()

            now = time.time()
            with self.state_lock:
                self.next_full_cycle_timestamp = now
                self.next_light_cycle_timestamp = now if light_enabled else float('inf')

            while not self.shutdown_event.is_set():
                try:
                    self.wake_event.clear()

                    # Check Neural Link for user messages
                    process_neural_link(self.llm_analyzer, context_data={'status': self.status})

                    now = time.time()
                    time_to_full = max(0, self.next_full_cycle_timestamp - now)
                    time_to_light = float('inf')
                    if light_enabled:
                        time_to_light = max(0, self.next_light_cycle_timestamp - now)

                    sleep_duration = min(time_to_full, time_to_light)

                    if sleep_duration > 0:
                        with self.state_lock:
                            self.status = "ACECHANDO"

                        # Wait for timeout OR signal (commands)
                        self.wake_event.wait(timeout=sleep_duration)

                        if self.shutdown_event.is_set():
                            break

                    now = time.time()
                    if now >= self.next_full_cycle_timestamp:
                        with self.state_lock:
                            self.status = "CAZANDO (CICLO COMPLETO)"

                        self.performance_monitor.start_timer("full_cycle")
                        logger.info(f"--- TIBURON-01: STARTING NEW ANALYSIS CYCLE ({time.ctime()}) ---")

                        target_slugs = self.config_manager.get_target_slugs()

                        # Bolt Optimization: Batch Fetching
                        logger.info("Fetching batch metrics for all targets...")
                        batch_data = get_batch_metrics(target_slugs)

                        logger.info("Fetching Fear & Greed history...")
                        fng_history = get_fear_and_greed_history(limit=300)

                        failure_count = 0
                        total_assets = len(target_slugs)

                        for slug in target_slugs:
                             try:
                                 success = self._run_analysis_cycle(slug, pre_fetched_data=batch_data.get(slug), fear_greed_history=fng_history)
                                 if not success:
                                     failure_count += 1
                             except Exception as e:
                                 logger.error(f"Unexpected error analyzing {slug}: {e}", exc_info=True)
                                 failure_count += 1

                        # --- CIRCUIT BREAKER GLOBAL ---
                        if total_assets > 0:
                            failure_rate = failure_count / total_assets
                            failure_threshold = self.config_manager.get_circuit_breaker_failure_threshold()

                            if failure_rate >= failure_threshold:
                                cooldown = self.config_manager.get_circuit_breaker_cooldown()
                                logger.critical(
                                    f"🔥 CIRCUIT BREAKER TRIGGERED! Failure Rate: {failure_rate:.2%} (Threshold: {failure_threshold:.2%}). "
                                    f"Aborting cycle and cooling down for {cooldown}s."
                                )

                                msg = f"🔥 **CIRCUIT BREAKER TRIGGERED** 🔥\n\n" \
                                      f"Failure Rate: {failure_rate:.2%}\n" \
                                      f"Threshold: {failure_threshold:.2%}\n" \
                                      f"System is cooling down for {cooldown}s."
                                self._send_notification(msg)

                                with self.state_lock:
                                    self.status = "CIRCUIT BREAKER (ENFRIAMIENTO)"
                                    # Set next full cycle to now + cooldown
                                    self.next_full_cycle_timestamp = time.time() + cooldown
                                    # Skip the standard interval update and global tasks to prevent bad data pollution
                                continue

                        # Run global tasks after all assets are processed (only if circuit breaker didn't trigger)
                        performance_metrics = analyze_performance()
                        update_kpi_file(performance_metrics)
                        self.meta_agent.optimize_strategy()
                        self.meta_agent.optimize_roles()

                        # Check for adaptive parameter optimization (heavy task)
                        if self.meta_agent.should_optimize_parameters():
                            logger.info("⏳ Starting Periodic Strategy Parameter Optimization (Adaptive Evolution)...")
                            self.meta_agent.optimize_strategy_parameters()
                            logger.info("✅ Strategy Parameter Optimization Completed.")

                        cycle_duration = self.performance_monitor.stop_timer("full_cycle")
                        self.performance_monitor.log_performance("Full Cycle", cycle_duration)

                        with self.state_lock:
                            self.next_full_cycle_timestamp = time.time() + full_interval
                        logger.info(f"--- FULL CYCLE COMPLETE. ---")

                    elif light_enabled and now >= self.next_light_cycle_timestamp:
                        with self.state_lock:
                            self.status = "ACECHANDO (CICLO LIGERO)"
                        self.run_light_cycle()
                        with self.state_lock:
                            self.next_light_cycle_timestamp = time.time() + light_interval

                except Exception as e:
                    with self.state_lock:
                        self.status = "ERROR CRÍTICO"
                    logger.critical(f"FATAL ERROR occurred during analysis cycle: {e}", exc_info=True)
                    self._send_notification(f"💀 **CRITICAL SYSTEM FAILURE** 💀\n\nError: {str(e)}")
                    time.sleep(60)
        finally:
            with self.state_lock:
                self.status = "APAGANDO"
            logger.info("--- TIBURON-01 SHUTTING DOWN. SAVING STATE. ---")
            if self.telegram_bot:
                self.telegram_bot.stop_polling()
            self.sentiment_analyzer.save_state()
        logger.debug("TiburonBot.run completed.")

if __name__ == "__main__":
    bot = TiburonBot()
    bot.run()
