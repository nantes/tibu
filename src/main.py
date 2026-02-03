import os
import time
import pandas as pd
import threading
import uuid
import signal
import sys
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from pathlib import Path
import logging
from src.config.logger import setup_logger

# Setup logger immediately
setup_logger()
logger = logging.getLogger(__name__)

# --- ENVIRONMENT LOADING ---
try:
    dotenv_path = Path(__file__).resolve().parent.parent / '.env'
    if dotenv_path.is_file():
        load_dotenv(dotenv_path=dotenv_path)
    else:
        logging.warning("No .env file found. Running in Survival Mode.")
except Exception as e:
    logging.critical(f"Error loading .env: {e}", exc_info=True)

# Local imports
from src.config.manager import ConfigManager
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
from src.signals.vision import VisualCortex
from src.signals.satellite import SatelliteAnalyzer
from src.signals.whale_alert import WhaleAlertAnalyzer
from src.signals.llm_analysis import LLMAnalyzer
from src.fear_greed.fetcher import get_fear_and_greed_index, get_fear_and_greed_history
from src.signals.fear_greed import get_fear_greed_signal
from src.onchain.analyzer import analyze_onchain_data
from src.volatility.analyzer import get_normalized_atr, get_volatility_signal
from src.broker.mexc_client import MexcBroker
from src.broker.mexc_futures import MexcFuturesBroker
from src.broker.simulation_broker import SimulationBroker
from src.risk.position_sizer import calculate_position_size
from src.broker.position_manager import check_and_update_trades
from src.learning.meta_agent import MetaAgent
from src.trade_recorder.recorder import record_trade, get_open_trades, update_trade_outcome
from src.trade_recorder.performance_analyzer import analyze_performance, update_kpi_file
from src.market_regime.detector import detect_market_regime
from src.utils.performance_monitor import PerformanceMonitor
from src.notification.telegram_bot import TelegramBot
from src.notification.discord_bot import DiscordBot
from src.utils.neural import process_neural_link

class TiburonBot:
    def __init__(self):
        logger.debug("Initializing TiburonBot...")
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        self.config_manager = ConfigManager()
        self.trading_type = self.config_manager._get_config_value("trading_type", "spot").lower()
        self.leverage = self.config_manager._get_config_value("leverage", 1)

        # Broker Setup
        if self.config_manager.is_simulation_mode():
            self.broker = SimulationBroker(leverage=self.leverage)
            logger.info(f"SIMULATION MODE ({self.trading_type.upper()}) @ {self.leverage}x")
        elif not self.config_manager.is_paper_trading_mode():
            if self.trading_type == "futures":
                self.broker = MexcFuturesBroker()
            else:
                self.broker = MexcBroker()
            logger.info(f"REAL TRADING MODE ({self.trading_type.upper()})")
        else:
            self.broker = None
            logger.info("PAPER TRADING MODE (Shadow)")

        initialize_database(self.config_manager.get_database_path())
        
        llm_config = self.config_manager.get_llm_config()
        self.llm_analyzer = LLMAnalyzer(model=llm_config.get("model", "llama3"))
        
        self.sentiment_analyzer = SentimentAnalyzer(llm_analyzer=self.llm_analyzer)
        self.echo_analyzer = EchoAnalyzer(similarity_threshold=self.config_manager.get_echo_similarity_threshold())
        self.ecosystem_analyzer = EcosystemAnalyzer()
        self.performance_monitor = PerformanceMonitor()
        self.meta_agent = MetaAgent(config_manager=self.config_manager)
        
        # Satellite & Whale Alert
        sat_cfg = self.config_manager.get_satellite_config()
        self.satellite_analyzer = SatelliteAnalyzer(fetch_interval_seconds=sat_cfg.get("fetch_interval_seconds", 14400))
        
        whale_cfg = self.config_manager.get_whale_alert_config()
        self.whale_alert_analyzer = WhaleAlertAnalyzer(fetch_interval_seconds=whale_cfg.get("fetch_interval_seconds", 3600))

        # Microstructure (Multiple Assets)
        self.liquidity_analyzers = {}
        for slug in self.config_manager.get_target_slugs():
            self.liquidity_analyzers[slug] = LiquidityAnalyzer()

        # Initialize Visual Cortex
        self.visual_cortex = VisualCortex(self.llm_analyzer)

        # Notifications
        tel_cfg = self.config_manager.get_telegram_config()
        self.telegram_bot = TelegramBot(token=tel_cfg.get("bot_token"), chat_id=tel_cfg.get("chat_id"), enabled=tel_cfg.get("enabled", False))
        
        self.state_lock = threading.Lock()
        self.shutdown_event = threading.Event()
        self.wake_event = threading.Event()
        self.status = "INICIALIZANDO"
        self.next_full_cycle_timestamp = time.time()
        self.next_light_cycle_timestamp = time.time()
        self.start_time = time.time()
        self.pending_trade = None
        self.emergency_pause = False

    def _signal_handler(self, signum, frame):
        logger.info(f"🛑 Signal {signum} received. Closing...")
        self.shutdown_event.set()
        self.wake_event.set()

    def _heartbeat(self):
        while not self.shutdown_event.is_set():
            try:
                with self.state_lock:
                    now = time.time()
                    diff = max(0, self.next_full_cycle_timestamp - now)
                    logger.info(f"(heartbeat) - STATE: {self.status}. Next full cycle: {round(diff/60)} min")
                time.sleep(15)
            except Exception as e: logger.error(f"Heartbeat err: {e}")

    def _handle_telegram_command(self, command: str, args: list, chat_id: str):
        logger.info(f"Command: {command}")
        response = "Comando no reconocido."
        try:
            cmd = command.strip().lower()
            if cmd == "/status":
                response = f"🦈 **TIBURÓN STATUS** 🦈\n\nState: {self.status}\nMode: {self.trading_type.upper()}\nUptime: {round(time.time()-self.start_time)}s"
            elif cmd in ['/balance', '/wallet', '/cartera']:
                response = "💰 **CARTERA** 💰\n\n"
                if isinstance(self.broker, SimulationBroker):
                    w = self.broker._read_wallet()
                    response += f"💵 USDT: {w.get('usdt_balance', 0):.2f}\n"
                    pos = w.get('positions', {})
                    if not pos: response += "\n*Sin posiciones abiertas en broker.*"
                    for s, p in pos.items():
                        cp = get_live_price(s) or p['entry_price']
                        pnl = (cp - p['entry_price']) * p['quantity'] if p['side'] == 'LONG' else (p['entry_price'] - cp) * p['quantity']
                        emoji = "🟢" if pnl >= 0 else "🔴"
                        response += f"\n🔹 **{s}** ({p['side']} {p['leverage']}x)\n" \
                                    f"   Cant: {p['quantity']:.4f}\n" \
                                    f"   Entry: {p['entry_price']:.2f} | Price: {cp:.2f}\n" \
                                    f"   {emoji} PnL: ${pnl:.2f}\n"
                else: response = "⚠️ Solo simulación soportada en /balance por ahora."
            elif cmd in ['/positions', '/posiciones']:
                trades = get_open_trades()
                if not trades:
                    response = "📂 No hay posiciones abiertas registradas en DB."
                else:
                    response = f"📊 **POSICIONES ACTIVAS ({len(trades)})** 📊\n\n"
                    for t in trades:
                        cp = get_live_price(t['symbol']) or t['entry_price']
                        pnl_p = ((cp - t['entry_price']) / t['entry_price']) * (100 if t['decision'] == 'LONG' else -100)
                        emoji = "🟢" if pnl_p >= 0 else "🔴"
                        response += f"🔹 **{t['symbol']}** ({t['decision']})\n" \
                                    f"   {emoji} PnL: {pnl_p:.2f}%\n" \
                                    f"   Entry: {t['entry_price']:.2f} | Now: {cp:.2f}\n" \
                                    f"   SL: {t.get('stop_loss', 0):.2f} | TP: {t.get('take_profit', 0):.2f}\n\n"
            elif cmd == "/sentiment":
                b = self.sentiment_analyzer.last_breakdown
                if not b: response = "🧠 Sin datos."
                else:
                    response = "🧠 **SENTIMENT** 🧠\n\n"
                    for s, v in b.items(): response += f"🔹 {s.capitalize()}: {v:.4f}\n"
            elif cmd in ['/vision', '/opinion']:
                response = "🦈 **Sintonizando Mente Colmena...** (Analizando...)"
                if self.telegram_bot: self.telegram_bot.send_message(response)
                
                # Gather Fresh Context
                slug = self.config_manager.get_target_slug()
                mexc_symbol = self.config_manager.get_mexc_symbol(slug)
                primary_df = get_mexc_candles(mexc_symbol, '1d')
                
                context_data = {}
                if not primary_df.empty:
                    mkt_ctx = MarketDataContext(primary_df, pair_symbol=mexc_symbol)
                    regime = detect_market_regime(mkt_ctx, 200, 0.05)
                    price = mkt_ctx.get_current_price()
                    
                    # Signals
                    # AnalysisEngine not needed here, calculating raw signals directly
                    
                    sent_data = self.sentiment_analyzer.get_fused_sentiment(
                        asset_slug=slug,
                        asset_cashtag=self.config_manager.get_cashtag(slug),
                        stocktwits_symbol=self.config_manager.get_stocktwits_symbol(slug)
                    )
                    
                    micro_sig = get_microstructure_signal(mkt_ctx, self.liquidity_analyzers.get(slug))
                    # Simplified Technical Signal (Trend)
                    sma = primary_df.ta.sma(length=50).iloc[-1] if len(primary_df) > 50 else price
                    tech_sig = -1 if price < sma else 1
                    
                    context_data = {
                        'price': price,
                        'regime': regime,
                        'technical_signal': tech_sig,
                        'sentiment_score': sent_data['fused_score'],
                        'microstructure_signal': micro_sig
                    }

                import sqlite3
                conn = sqlite3.connect(self.config_manager.get_database_path())
                history = pd.read_sql_query("SELECT * FROM trade_log ORDER BY trade_id DESC LIMIT 5", conn).to_dict('records')
                conn.close()

                vision_text = self.llm_analyzer.get_market_opinion(context_data, trade_history=history)
                response = vision_text

            elif cmd in ['/senses', '/sentidos']:
                if self.telegram_bot: self.telegram_bot.send_message("🦈 **Escaneando Sensores Biológicos...**")
                
                slug = self.config_manager.get_target_slug()
                mexc_symbol = self.config_manager.get_mexc_symbol(slug)
                primary_df = get_mexc_candles(mexc_symbol, '1d')
                
                if primary_df.empty:
                    response = "⚠️ Error: No hay datos de mercado disponibles."
                else:
                    # 1. Calculate Context & Signals
                    mkt_ctx = MarketDataContext(primary_df, pair_symbol=mexc_symbol)
                    regime = detect_market_regime(mkt_ctx, 200, 0.05)
                    price = mkt_ctx.get_current_price()
                    
                    # Technical
                    from src.signals.technical import get_technical_signal
                    cfg = self.config_manager.get_strategy_config()
                    tech_params = cfg.get("params", {})
                    # Ensure defaults are set if missing in config
                    tech_params.setdefault('rsi_len', 14)
                    tech_params.setdefault('sma_len', 50)
                    tech_params.setdefault('bband_len', 20)
                    tech_params.setdefault('confluence_n_signals', 2)
                    
                    tech_sig = get_technical_signal(mkt_ctx, tech_params)
                    
                    # Sentiment
                    sent_data = self.sentiment_analyzer.get_fused_sentiment(
                        asset_slug=slug,
                        asset_cashtag=self.config_manager.get_cashtag(slug),
                        stocktwits_symbol=self.config_manager.get_stocktwits_symbol(slug)
                    )
                    sent_sig = sent_data['fused_score']
                    
                    # Microstructure
                    micro_sig = get_microstructure_signal(mkt_ctx, self.liquidity_analyzers.get(slug))
                    
                    # Volatility
                    from src.volatility.analyzer import get_normalized_atr, get_volatility_signal
                    natr = get_normalized_atr(mkt_ctx)
                    vol_sig = get_volatility_signal(natr, 0.005, 10.0) # Using default thresholds

                    # 2. Get Weights
                    weights = self.config_manager.get_weights_for_regime(regime)
                    
                    # 3. Format Report
                    msg = f"🦈 **SISTEMA SENSORIAL TIBURÓN** 🦈\n"
                    msg += f"📡 **Régimen:** {regime}\n"
                    msg += f"💰 **Precio:** {price:.2f}\n\n"
                    
                    # Map signals to names and values
                    senses_map = {
                        "technical": tech_sig,
                        "sentiment": sent_sig,
                        "microstructure": micro_sig,
                        "volatility": vol_sig,
                        "onchain": 0.0, # Placeholder
                        "derivatives": 0.0, # Placeholder
                        "vision": 0.0, # Placeholder for LLM vision if strictly quantified
                        "echo": 0.0
                    }

                    for sense_name, weight in weights.items():
                        if weight <= 0: continue # Skip unused senses
                        
                        val = senses_map.get(sense_name, 0.0)
                        
                        # Icon & Direction
                        if val > 0.05:
                            icon = "🟢 LONG"
                        elif val < -0.05:
                            icon = "🔴 SHORT"
                        else:
                            icon = "⚪ NEUTRO"
                            
                        # Intensity Bar
                        intensity = abs(val) * 100
                        bar_len = int(intensity / 10)
                        bar = "▮" * bar_len + "▯" * (10 - bar_len)
                        
                        msg += f"🔹 **{sense_name.upper()}** ({weight:.1f}x)\n"
                        msg += f"   {icon} ({intensity:.1f}%)\n"
                        msg += f"   `{bar}`\n"
                    
                    response = msg

            elif cmd == "/force":
                self.next_full_cycle_timestamp = time.time()
                self.wake_event.set()
                response = "⚡ Ciclo forzado."
            
            elif cmd == "/ping":
                response = "Pong 🏓"
            
            elif cmd == "/stop":
                self.shutdown_event.set()
                self.wake_event.set()
                response = "🛑 Bot detenido por el usuario."

            elif cmd == "/close":
                target = args[0].upper() if args else None
                if not target:
                    response = "⚠️ Uso: `/close all` o `/close <SYMBOL>`"
                else:
                    trades = get_open_trades() if target == 'ALL' else get_open_trades(symbol=target)
                    if not trades:
                        response = f"⚠️ No hay posiciones registradas para {target} en la DB."
                    else:
                        c, msg = 0, ""
                        for t in trades:
                            symbol = t['symbol']
                            trade_id = t['trade_id']
                            # Attempt to close in broker
                            res = self.broker.close_position(symbol) if self.broker else {"error": "No broker"}
                            
                            # Sync DB even if broker fails (e.g. position already closed manually or ghost trade)
                            force_sync = False
                            if "error" in res:
                                if "No open position" in str(res.get('error')) or "No balance" in str(res.get('error')):
                                    force_sync = True
                                    msg += f"⚠️ {symbol}: No estaba en broker, forzando cierre en DB.\n"
                                else:
                                    msg += f"❌ {symbol}: Error broker: {res.get('error')}\n"
                            else:
                                msg += f"✅ {symbol} cerrado correctamente.\n"
                                force_sync = True

                            if force_sync:
                                cur_p = get_live_price(symbol) or t['entry_price']
                                pnl = ((cur_p - t['entry_price']) / t['entry_price']) * (1 if t['decision'] == 'LONG' else -1)
                                update_trade_outcome(trade_id, "MANUAL_CLOSE", exit_price=cur_p, pnl_percent=pnl)
                                c += 1
                        
                        response = f"📉 **RESULTADO DEL CIERRE** 📉\n\n{msg}\nTotal sincronizados: {c}/{len(trades)}"
            
            elif cmd in ['/yes', '/confirm', '/si']:
                if self.pending_trade:
                    # Check expiry (e.g., 5 minutes)
                    timestamp = self.pending_trade.get('timestamp')
                    if time.time() - timestamp > 300:
                        response = "⏳ **Tiempo de confirmación expirado.** La oportunidad ha caducado."
                        self.pending_trade = None
                    else:
                        # Execute Trade
                        pt = self.pending_trade
                        msg_exec = "🦈 **EJECUTANDO ORDEN CONFIRMADA**...\n"
                        if self.telegram_bot: self.telegram_bot.send_message(msg_exec)
                        
                        # Re-verify no position (double check)
                        existing = get_open_trades(symbol=pt['symbol'])
                        if existing:
                            response = f"⚠️ Ya existe una posición para {pt['symbol']}."
                        else:
                            # Recalculate Qty based on current balance? Or use stored? 
                            # Using stored QTY and params for consistency with the signal.
                            res = self.broker.place_order(
                                pt['symbol'], 
                                'BUY' if pt['decision'] == 'LONG' else 'SELL', 
                                'MARKET', 
                                pt['qty']
                            )
                            
                            if "error" not in res:
                                record_trade(
                                    pt['decision'], 'PENDING', pt['price'], pt['qty'], 
                                    pt['signals'], pt['regime'], symbol=pt['symbol'], 
                                    stop_loss=pt['stop_loss'], take_profit=pt['take_profit']
                                )
                                response = f"✅ **ORDEN ENVIADA**\nEntry estimada: {pt['price']}\nSL: {pt['stop_loss']:.2f} | TP: {pt['take_profit']:.2f}"
                            else:
                                response = f"❌ **ERROR EJECUCIÓN:** {res.get('error')}"
                        
                        self.pending_trade = None
                else:
                    response = "🤷 No hay operaciones pendientes de confirmación."

            elif cmd in ['/no', '/cancel']:
                if self.pending_trade:
                    self.pending_trade = None
                    response = "🚫 **Operación CANCELADA por el usuario.**"
                else:
                    response = "🤷 No hay operaciones pendientes."
            
            elif cmd == "/resume":
                if self.emergency_pause:
                    self.emergency_pause = False
                    response = "🔄 **REANUDANDO OPERACIONES.** El bloqueo de Cisne Negro ha sido levantado."
                    self.wake_event.set()
                else:
                    response = "✅ El bot ya está operando normalmente."

        except Exception as e: response = f"⚠️ Error: {e}"
        if self.telegram_bot: self.telegram_bot.send_message(response)

    def _run_analysis_cycle(self, target_slug: str) -> bool:
        logger.info(f"--- 🦈 Deep Predator Cycle: {target_slug} ---")
        mexc_symbol = self.config_manager.get_mexc_symbol(target_slug)
        primary_df = get_mexc_candles(mexc_symbol, '1d')
        if primary_df.empty: return False

        context = MarketDataContext(primary_df, pair_symbol=mexc_symbol)
        regime = detect_market_regime(context, 200, 0.05)
        price = context.get_current_price()
        
        # 1. Gather Signals
        cfg = self.config_manager.get_strategy_config()
        strat_class = STRATEGY_MAP.get(cfg.get("name"))
        params = cfg.get("params", {}).copy()
        params.update({
            'weights': self.config_manager.get_weights_for_regime(regime),
            'echo_analyzer': self.echo_analyzer,
            'ecosystem_analyzer': self.ecosystem_analyzer
        })
        
        engine = AnalysisEngine(strategy=strat_class(**params))
        
        # Signal Extraction with Percentages
        # Ensure tech params defaults
        tech_params = params.copy()
        tech_params.setdefault('rsi_len', 14)
        tech_params.setdefault('sma_len', 50)
        tech_params.setdefault('bband_len', 20)
        tech_params.setdefault('confluence_n_signals', 2)
        
        tech_sig = engine.get_technical_signal(context, params=tech_params)
        
        sent_data = self.sentiment_analyzer.get_fused_sentiment(
            asset_slug=target_slug,
            asset_cashtag=self.config_manager.get_cashtag(target_slug),
            stocktwits_symbol=self.config_manager.get_stocktwits_symbol(target_slug)
        )
        natr = get_normalized_atr(context)
        volat_sig = get_volatility_signal(natr, 0.005, 10.0)
        
        # --- Black Swan Circuit Breaker ---
        if natr > 15.0:
            logger.critical(f"🌪️ BLACK SWAN DETECTED: NATR is {natr:.2f}%!")
            self.emergency_pause = True
            msg = f"🚨 **ALERTA DE CISNE NEGRO** 🚨\nLa volatilidad extrema detectada ({natr:.2f}%).\n" \
                  f"He pausado todas las operaciones por seguridad.\n" \
                  f"👉 Responde `/resume` para levantar el bloqueo."
            if self.telegram_bot: self.telegram_bot.send_message(msg)
            return False

        micro_sig = get_microstructure_signal(context, self.liquidity_analyzers.get(target_slug))
        
        # --- Visual Cortex Analysis ---
        vision_data = self.visual_cortex.analyze_pattern(primary_df, mexc_symbol)
        vision_sig = vision_data.get('signal_value', 0)
        vision_reason = vision_data.get('reasoning', 'No pattern')
        
        signals = {
            'technical': tech_sig,
            'sentiment': sent_data,
            'volatility': volat_sig,
            'microstructure': micro_sig,
            'vision': vision_sig,
            'vision_data': vision_data # Pass full data for logging/reasoning
        }
        
        # Verbose Logging
        logger.info(f"📊 VARIABLES: Price={price:.2f} | Technical={tech_sig*100:.1f}% | Sentiment={sent_data['fused_score']*100:.1f}% | Micro={micro_sig*100:.1f}% | Vision={vision_sig*100:.1f}% ({vision_data.get('pattern')})")
        
        # 2. Base Strategy Decision
        base_decision = engine.analyze(signals, market_context=context)
        
        # 3. Deep LLM Predator Reasoning
        import sqlite3
        conn = sqlite3.connect(self.config_manager.get_database_path())
        history = pd.read_sql_query("SELECT * FROM trade_log ORDER BY trade_id DESC LIMIT 5", conn).to_dict('records')
        conn.close()
        
        llm_context = {
            'price': price,
            'technical_signal': tech_sig,
            'sentiment_score': sent_data['fused_score'],
            'microstructure_signal': micro_sig,
            'visual_trend': vision_data.get('signal', 'NEUTRAL'),
            'visual_reasoning': vision_reason,
            'regime': regime
        }
        
        logger.info("🧠 Cerebro Profundo analizando situación (con input visual)...")
        llm_analysis = self.llm_analyzer.get_deep_predator_reasoning(llm_context, trade_history=history)
        llm_decision = llm_analysis.get('decision', 'NEUTRAL')
        
        logger.info(f"🧠 LLM REASONING: {llm_analysis.get('reasoning')}")
        logger.info(f"🧠 LLM DECISION: {llm_decision} (Confidence: {llm_analysis.get('confidence')*100:.1f}%)")
        
        # 4. Final Execution Logic (Hysteresis & Conflict Resolution)
        final_decision = 'NEUTRAL'
        if base_decision == llm_decision:
            final_decision = base_decision
        elif llm_decision in ['LONG', 'SHORT']:
             final_decision = llm_decision # LLM can override if confidence is high
        
        # Check Hysteresis (No flipping in < 30m)
        if history and (datetime.now(timezone.utc) - datetime.fromisoformat(history[0]['timestamp'])).total_seconds() < 1800:
            if final_decision != 'NEUTRAL' and final_decision != history[0]['decision']:
                logger.warning(f"🕒 HYSTERESIS: Refusing to flip from {history[0]['decision']} to {final_decision} so quickly.")
                final_decision = 'NEUTRAL'

        if final_decision in ['LONG', 'SHORT']:
            existing_trades = get_open_trades(symbol=mexc_symbol)
            if existing_trades:
                logger.info(f"Position already exists for {mexc_symbol}. Skipping.")
                return False

            # HFT-Inspired SL/TP (Dynamic ATR-based)
            atr = get_normalized_atr(context) * price / 100
            sl = price - (atr * 1.5) if final_decision == 'LONG' else price + (atr * 1.5)
            tp = price + (atr * 3.0) if final_decision == 'LONG' else price - (atr * 3.0)
            
            qty = calculate_position_size(self.broker.get_usdt_balance(), 0.02, price, sl, mexc_symbol)
            if qty > 0:
                # Check for Manual Confirmation
                tel_cfg = self.config_manager.get_telegram_config()
                require_conf = tel_cfg.get("require_confirmation", False)
                
                if require_conf:
                    self.pending_trade = {
                        'symbol': mexc_symbol,
                        'decision': final_decision,
                        'qty': qty,
                        'price': price,
                        'stop_loss': sl,
                        'take_profit': tp,
                        'signals': signals,
                        'regime': regime,
                        'timestamp': time.time()
                    }
                    msg = f"🚨 **CONFIRMACIÓN REQUERIDA** 🚨\n\nPredator sugiere: **{final_decision}** en {mexc_symbol}\n" \
                          f"Price: {price:.2f}\n🛡️ SL: {sl:.2f} | 🎯 TP: {tp:.2f}\n" \
                          f"Confidence: {llm_analysis.get('confidence')*100:.0f}%\n" \
                          f"Reason: {llm_analysis.get('reasoning')}\n\n" \
                          f"👉 Responde `/yes` para ejecutar o `/no` para cancelar."
                    if self.telegram_bot: self.telegram_bot.send_message(msg)
                    logger.info(f"Signal generated ({final_decision}), waiting for user confirmation.")
                    return True 

                res = self.broker.place_order(mexc_symbol, 'BUY' if final_decision == 'LONG' else 'SELL', 'MARKET', qty, price=price)
                if "error" not in res:
                    record_trade(final_decision, 'PENDING', price, qty, signals, regime, symbol=mexc_symbol, stop_loss=sl, take_profit=tp)
                    msg = f"🦈 **PREDADOR ATACANDO** 🦈\n\nDecision: {final_decision} (LLM Conf: {llm_analysis.get('confidence')*100:.0f}%)\nPrice: {price:.2f}\n🛡️ SL: {sl:.2f} | 🎯 TP: {tp:.2f}\n\nReason: {llm_analysis.get('reasoning')}"
                    if self.telegram_bot: self.telegram_bot.send_message(msg)
        
        return True

    def run(self):
        threading.Thread(target=self._heartbeat, daemon=True).start()
        if self.telegram_bot and self.telegram_bot.enabled: self.telegram_bot.start_polling(self._handle_telegram_command)
        
        while not self.shutdown_event.is_set():
            try:
                if self.emergency_pause:
                    self.status = "PAUSA_EMERGENCIA"
                    self.wake_event.clear()
                    self.wake_event.wait(timeout=60) # Check again in 1 min
                    continue

                self.status = "CAZANDO"
                successes = 0
                failures = 0
                target_slugs = self.config_manager.get_target_slugs()

                for slug in target_slugs:
                    if self._run_analysis_cycle(slug):
                        successes += 1
                    else:
                        failures += 1
                
                # --- Circuit Breaker (Technical/API failures) ---
                total = len(target_slugs)
                fail_rate = failures / total if total > 0 else 0
                threshold = self.config_manager.get_circuit_breaker_failure_threshold()
                
                if fail_rate >= threshold and total > 0:
                    cooldown = self.config_manager.get_circuit_breaker_cooldown()
                    logger.warning(f"🛑 CIRCUIT BREAKER TRIGGERED: Failure rate {fail_rate*100:.1f}% >= {threshold*100:.1f}%")
                    self.status = "COOLDOWN"
                    if self.telegram_bot:
                        self.telegram_bot.send_message(f"🚨 **CIRCUIT BREAKER ACTIVADO** 🚨\nTasa de fallos técnicos: {fail_rate*100:.1f}%\nEntrando en cooldown de {cooldown}s.")
                    
                    self.next_full_cycle_timestamp = time.time() + cooldown
                    self.wake_event.clear()
                    self.wake_event.wait(timeout=cooldown)
                    continue

                cur_p = get_live_price("BTCUSDT")
                if cur_p:
                    updated = check_and_update_trades(cur_p, self.config_manager)
                    if updated and self.telegram_bot:
                        self.telegram_bot.send_message("📉 **POSICIÓN CERRADA**\nSe ha alcanzado un SL o TP. Revisa `/balance`.")
                
                self.status = "ACECHANDO"
                # Clear the event so /force doesn't loop
                self.wake_event.clear()
                self.wake_event.wait(timeout=self.config_manager.get_full_cycle_interval())
            except Exception as e:
                logger.error(f"Loop error: {e}", exc_info=True)
                time.sleep(30)

if __name__ == "__main__":
    bot = TiburonBot()
    bot.run()
