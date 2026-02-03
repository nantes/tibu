import pandas as pd
import numpy as np
import logging
import os
import sqlite3
import sys
import time
from datetime import datetime
from tqdm import tqdm
import pandas_ta as ta

# Import components
from src.config.manager import ConfigManager
from src.config.logger import setup_logger
from src.data.context import MarketDataContext
from src.strategies import STRATEGY_MAP
from src.signals.technical import get_technical_signal
# from src.signals.vision import get_vision_signal
from src.signals.fear_greed import get_fear_greed_signal
from src.volatility.analyzer import get_normalized_atr, get_volatility_signal
from src.market_regime.detector import detect_market_regime
from src.broker.simulation_broker import SimulationBroker
from src.risk.position_sizer import calculate_position_size
from src.trade_recorder.recorder import record_trade, update_trade_outcome
from src.database.manager import initialize_database
from src.signals.echo import EchoAnalyzer

# We need to patch globals for the modules that rely on them
import src.database.manager
import src.signals.echo
import src.trade_recorder.recorder
import src.broker.position_manager

logger = logging.getLogger(__name__)

class LLMMock:
    def get_llm_signal(self, context):
        tech = context.get('technical_signal', 0)
        sent = context.get('sentiment_score', 0)
        if tech > 0 and sent > 0: return {"decision": "LONG", "confidence": 0.8}
        if tech < 0 and sent < 0: return {"decision": "SHORT", "confidence": 0.8}
        return {"decision": "NEUTRAL", "confidence": 1.0}

class BacktestConfigManager(ConfigManager):
    """
    A wrapper around ConfigManager to override specific values for backtesting.
    Since ConfigManager is a singleton, we use this wrapper to intercept calls.
    """
    def __init__(self, db_path: str):
        # We do not call super().__init__ because ConfigManager is a singleton
        # and we just want to wrap the instance logic.
        self._real_config = ConfigManager()
        self._db_path = db_path
        self._overrides = {}

    def set_override(self, key, value):
        self._overrides[key] = value

    def get_database_path(self) -> str:
        return self._db_path

    def get_optimized_parameters(self, regime: str) -> dict:
        # Check for overrides
        if "optimized_parameters" in self._overrides:
            overrides = self._overrides["optimized_parameters"]
            if regime in overrides:
                return overrides[regime]
        return self._real_config.get_optimized_parameters(regime)

    def __getattr__(self, name):
        # Delegate everything else to the real ConfigManager
        return getattr(self._real_config, name)

class BacktestEngine:
    def __init__(self, data_path: str, db_path: str = "data/backtest_lair.db", data_freshness_hours: int = 24):
        self.data_path = data_path
        self.db_path = db_path
        self.data_freshness_hours = data_freshness_hours
        self.logger = logging.getLogger(__name__)
        self._setup_environment()

        # Initialize Config Wrapper
        self.config = BacktestConfigManager(self.db_path)

        # Pre-load data to improve performance on repeated runs
        self.df = None
        self._load_data()

    def _load_data(self):
        # Check if file exists
        if os.path.exists(self.data_path):
            # Check freshness
            try:
                mtime = os.path.getmtime(self.data_path)
                age_seconds = time.time() - mtime
                if age_seconds > (self.data_freshness_hours * 3600):
                    self.logger.warning(f"Master data file is stale ({age_seconds/3600:.1f} hours old). Regenerating...")
                    self._generate_data_from_db()
            except Exception as e:
                self.logger.error(f"Error checking file freshness: {e}")
        else:
            self.logger.warning(f"Master data file not found: {self.data_path}. Attempting to generate from DB...")
            self._generate_data_from_db()

        if not os.path.exists(self.data_path):
            self.logger.critical(f"Failed to load or generate master data file: {self.data_path}")
            return

        try:
            self.df = pd.read_csv(self.data_path, index_col=0, parse_dates=True)
            # Ensure index is datetime
            self.df.index = pd.to_datetime(self.df.index)
            self.logger.info(f"Historical ocean loaded: {len(self.df)} candles.")
        except Exception as e:
            self.logger.error(f"Error loading data from {self.data_path}: {e}")

    def _generate_data_from_db(self):
        """
        Generates the master ocean CSV from the main database if it doesn't exist.
        """
        self.logger.info("Generating master data from database...")

        # We need the real ConfigManager to get the source DB path
        # BacktestConfigManager wraps it, but let's use the singleton directly
        # to ensure we get the system-wide configuration
        real_config = ConfigManager()
        source_db_path = real_config.get_database_path()

        if not os.path.exists(source_db_path):
            self.logger.critical(f"Source database not found at {source_db_path}. Cannot generate data.")
            return

        try:
            with sqlite3.connect(source_db_path) as conn:
                # Determine target symbol
                # Ideally this should be configurable, but backtest engine
                # often runs for a specific asset.
                target_slug = real_config.get_target_slug() or "bitcoin"
                # Map to MEXC symbol
                mexc_symbol = real_config.get_mexc_symbol(target_slug)

                # Check if this symbol exists in DB
                check_query = "SELECT COUNT(*) FROM market_data WHERE symbol = ?"
                count = conn.execute(check_query, (mexc_symbol,)).fetchone()[0]

                if count == 0:
                    # Fallback: check what symbols ARE available
                    available = pd.read_sql_query("SELECT DISTINCT symbol FROM market_data", conn)
                    if not available.empty:
                        mexc_symbol = available.iloc[0]['symbol']
                        self.logger.warning(f"Target {target_slug} not found in DB. Fallback to first available: {mexc_symbol}")
                    else:
                        self.logger.error("No symbols found in market_data.")
                        return

                self.logger.info(f"Extracting data for {mexc_symbol} from {source_db_path}...")

                query = "SELECT * FROM market_data WHERE symbol = ? ORDER BY timestamp ASC"
                df = pd.read_sql_query(query, conn, params=(mexc_symbol,))

                if df.empty:
                    self.logger.error(f"No data found for {mexc_symbol}.")
                    return

                # Process DataFrame
                df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')
                df.set_index('datetime', inplace=True)

                # Calculate fused sentiment
                weights = real_config.get_sentiment_fusion_weights()
                s_w = weights.get('santiment', 0.5)
                v_w = weights.get('vader', 0.5)

                # Handle missing columns gracefully
                if 'sentiment_santiment' not in df.columns: df['sentiment_santiment'] = 0
                if 'sentiment_vader' not in df.columns: df['sentiment_vader'] = 0

                df['sentiment_balance_total'] = (df['sentiment_santiment'].fillna(0) * s_w) + (df['sentiment_vader'].fillna(0) * v_w)

                # Map columns expected by BacktestEngine
                if 'funding_rate' in df.columns:
                    df['funding_rates_aggregated'] = df['funding_rate']
                else:
                    df['funding_rates_aggregated'] = 0

                # Map Fear & Greed from DB column
                if 'fear_greed_index' in df.columns:
                    df['fear_greed'] = df['fear_greed_index'].fillna(50)
                elif 'fear_greed' not in df.columns:
                    df['fear_greed'] = 50

                # Ecosystem: ethereum_close
                eth_symbol = "ETHUSDT"
                if mexc_symbol != eth_symbol:
                     eth_df = pd.read_sql_query("SELECT timestamp, close FROM market_data WHERE symbol = ?", conn, params=(eth_symbol,))
                     if not eth_df.empty:
                         eth_df['datetime'] = pd.to_datetime(eth_df['timestamp'], unit='s')
                         eth_df.set_index('datetime', inplace=True)
                         eth_df = eth_df.rename(columns={'close': 'ethereum_close'})
                         # Merge/Join
                         df = df.join(eth_df['ethereum_close'], how='left')
                         # Forward fill ETH price
                         df['ethereum_close'] = df['ethereum_close'].ffill()

                if 'ethereum_close' not in df.columns:
                     df['ethereum_close'] = df['close'] # Neutralize ecosystem signal

                # Save to CSV
                os.makedirs(os.path.dirname(self.data_path), exist_ok=True)
                df.to_csv(self.data_path)
                self.logger.info(f"Generated {self.data_path} with {len(df)} rows.")

        except Exception as e:
            self.logger.error(f"Error generating data from DB: {e}", exc_info=True)

    def _setup_environment(self):
        """Prepares the backtest environment (DB, logging)."""
        if not os.path.exists("data"):
            os.makedirs("data")

        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except PermissionError:
                self.logger.warning(f"Could not remove existing DB {self.db_path}. It might be in use.")
            except Exception as e:
                self.logger.error(f"Error removing DB {self.db_path}: {e}")

        # Patch global DB paths
        src.database.manager.DB_FILE = self.db_path
        src.signals.echo.DB_FILE = self.db_path
        src.trade_recorder.recorder.DB_FILE = self.db_path
        src.broker.position_manager.DB_FILE = self.db_path

        initialize_database(self.db_path)

        # Silenciar logs ruidosos
        logging.getLogger('src.data.context').setLevel(logging.WARNING)
        logging.getLogger('src.signals').setLevel(logging.WARNING)

    def run(self, strategy_params_overrides: dict = None, learning_enabled: bool = False, start_date: datetime = None, end_date: datetime = None, isolated_db_path: str = None, isolated_wallet_path: str = None):
        """
        Runs the backtest simulation.

        :param strategy_params_overrides: Optional dict to override optimized parameters per regime.
        :param learning_enabled: Whether to enable MetaAgent learning (slow).
        :param start_date: Optional start datetime for the simulation.
        :param end_date: Optional end datetime for the simulation.
        :param isolated_db_path: Optional path to an isolated database for this run (parallelization).
        :param isolated_wallet_path: Optional path to an isolated wallet for this run (parallelization).
        """
        if self.df is None or self.df.empty:
            self.logger.critical("No data loaded. Cannot run backtest.")
            return None

        # Determine active paths
        active_db_path = isolated_db_path if isolated_db_path else self.db_path

        # Apply overrides if any
        if strategy_params_overrides:
            self.config.set_override("optimized_parameters", strategy_params_overrides)

        # Use a copy to prevent side effects between runs if we modify it
        df = self.df.copy()

        # Filter by date if requested
        if start_date:
            df = df[df.index >= start_date]
        if end_date:
            df = df[df.index <= end_date]

        if df.empty:
            self.logger.warning(f"No data in range {start_date} - {end_date}")
            return None

        # Reset wallet
        wallet_file = isolated_wallet_path if isolated_wallet_path else self.config.get_simulation_wallet_path()
        if os.path.exists(wallet_file):
            os.remove(wallet_file)

        broker = SimulationBroker(wallet_path=isolated_wallet_path)
        echo_analyzer = EchoAnalyzer(similarity_threshold=self.config.get_echo_similarity_threshold(), db_file=active_db_path)
        llm_mock = LLMMock()

        # Initialize MetaAgent with our config wrapper
        meta_agent = None
        if learning_enabled:
            from src.learning.meta_agent import MetaAgent
            meta_agent = MetaAgent(config_manager=self.config)

        # Strategy Setup
        strategy_config = self.config.get_strategy_config()
        strategy_name = strategy_config.get("name", "ConfluenceStrategy")
        strategy_class = STRATEGY_MAP.get(strategy_name)

        atr_length = self.config.get_atr_length()
        sma_short, sma_long = self.config.get_sma_periods()
        regime_threshold = self.config.get_threshold_pct()

        # Vectorized Pre-calculation
        self.logger.info("⚡ Starting vectorized pre-calculations...")
        df.ta.sma(length=sma_short, append=True)
        df.ta.sma(length=sma_long, append=True)
        df.ta.rsi(length=14, append=True)
        df.ta.bbands(length=20, append=True)
        df.ta.atr(length=atr_length, append=True)

        col_atr = f"ATRr_{atr_length}"
        if col_atr not in df.columns:
             # Fallback logic if naming differs
             col_atr = next((c for c in df.columns if 'ATR' in c), None)

        self.logger.info("Pre-calculations complete.")

        equity_curve = []
        start_idx = sma_long
        mexc_symbol = "BTCUSDT"
        active_trades = {}

        for i in tqdm(range(start_idx, len(df)), desc="Simulating Hunt"):
            current_row = df.iloc[i]
            # Use iloc for slicing to avoid ambiguity with duplicate indices if any
            historical_slice = df.iloc[i-sma_long : i+1]
            current_price = current_row['close']

            # --- EXIT MANAGEMENT ---
            for tid in list(active_trades.keys()):
                trade = active_trades[tid]
                exit_triggered = False
                outcome = None

                if trade['side'] == 'LONG':
                    if current_price >= trade['tp']: exit_triggered, outcome = True, 'WIN'
                    elif current_price <= trade['sl']: exit_triggered, outcome = True, 'LOSS'
                else: # SHORT
                    if current_price <= trade['tp']: exit_triggered, outcome = True, 'WIN'
                    elif current_price >= trade['sl']: exit_triggered, outcome = True, 'LOSS'

                if exit_triggered:
                    exit_side = 'SELL' if trade['side'] == 'LONG' else 'BUY'
                    broker.place_order(mexc_symbol, exit_side, "MARKET", trade['quantity'], current_price)
                    update_trade_outcome(tid, outcome, db_file=active_db_path)
                    echo_analyzer.refresh_cache()
                    del active_trades[tid]

            # --- ANALYSIS ---
            context = MarketDataContext(historical_slice, pair_symbol=mexc_symbol, precompute=False)
            regime = detect_market_regime(context, sma_long, regime_threshold)
            weights = self.config.get_weights_for_regime(regime)

            signals = {}
            # Use our config wrapper which might have overrides
            params = self.config.get_optimized_parameters(regime)
            signals['technical'] = get_technical_signal(context, params)

            sent_val = current_row.get('sentiment_balance_total', 0)
            signals['sentiment'] = {
                'fused_score': sent_val,
                'signal': 1 if sent_val > 0.5 else (-1 if sent_val < -0.5 else 0),
                'frenzy_mode_active': abs(sent_val) > 2.0
            }

            # Simple mocks for onchain/derivatives if not in CSV, or take from CSV
            signals['onchain'] = 1 if current_row.get('exchange_inflow', 0) < current_row.get('exchange_outflow', 0) else -1
            signals['derivatives'] = 1 if current_row.get('funding_rates_aggregated', 0) < 0 else 0

            natr = get_normalized_atr(context)
            # Use overrides or config defaults for volatility
            min_vol = params.get('volatility_min_threshold', self.config.get_volatility_min_threshold())
            max_vol = params.get('volatility_max_threshold', self.config.get_volatility_max_threshold())
            signals['volatility'] = get_volatility_signal(natr, min_vol, max_vol)

            # Whale Alert Simulation
            inflow = current_row.get('exchange_inflow', 0)
            outflow = current_row.get('exchange_outflow', 0)
            # Use optimized parameters or defaults
            whale_shadow_threshold = params.get('whale_shadow_threshold', 3.0)
            whale_vol_sensitivity = params.get('whale_volatility_sensitivity', 0.5)

            # Simplified logic based on WhaleAlertAnalyzer
            if inflow > 10000000 and outflow > 10000000: # Turbulence Threshold (hardcoded for simulation approximation)
                effective_threshold = whale_shadow_threshold + (natr * whale_vol_sensitivity)
                max_vol_w = max(inflow, outflow)
                min_vol_w = min(inflow, outflow)
                ratio = max_vol_w / min_vol_w if min_vol_w > 0 else 999.0

                if ratio > effective_threshold:
                    signals['whale_alert'] = 0.5 if outflow > inflow else -0.5
                else:
                    signals['whale_alert'] = -2.0 # Danger
            else:
                total_vol = inflow + outflow
                if total_vol > 0:
                     signals['whale_alert'] = (outflow - inflow) / total_vol
                else:
                     signals['whale_alert'] = 0

            vision_window = params.get('vision_window', 5)
            vision_tolerance = params.get('vision_tolerance', 0.01)
            signals['vision'] = 0 # get_vision_signal(context, window=int(vision_window), tolerance=float(vision_tolerance))
            signals['llm'] = 1 if llm_mock.get_llm_signal({"technical_signal": signals['technical'], "sentiment_score": sent_val})['decision'] == 'LONG' else 0
            signals['fear_greed'] = get_fear_greed_signal(current_row.get('fear_greed', 50))

            # Ecosystem
            btc_change = (current_row['close'] / df.iloc[i-1]['close']) - 1 if i > 0 else 0
            eth_change = (current_row['ethereum_close'] / df.iloc[i-1]['ethereum_close']) - 1 if i > 0 else 0
            signals['ecosystem'] = 1 if (btc_change > 0 and eth_change > 0) else (0 if btc_change * eth_change >= 0 else -1)
            signals['microstructure'] = 0

            # Merge default strategy params with optimized params for the current regime
            strategy_params = strategy_config.get("params", {}).copy()
            strategy_params.update(params)
            
            # Remove weights from params if present to avoid collision with explicit arg
            if 'weights' in strategy_params:
                del strategy_params['weights']

            strategy_instance = strategy_class(
                weights=weights,
                echo_analyzer=echo_analyzer,
                ecosystem_analyzer=None,
                **strategy_params
            )
            final_decision = strategy_instance.analyze(signals)

            # --- ENTRY ---
            if final_decision in ['LONG', 'SHORT'] and not active_trades:
                sl_price, tp_price = None, None

                if self.config.use_dynamic_risk():
                    atr_value = current_row.get(col_atr, 0) if col_atr else 0
                    if atr_value > 0:
                        sl_mult = params.get('sl_atr_multiplier', self.config.get_sl_atr_multiplier())
                        tp_mult = params.get('tp_atr_multiplier', self.config.get_tp_atr_multiplier())

                        if final_decision == 'LONG':
                            sl_price = current_price - (atr_value * sl_mult)
                            tp_price = current_price + (atr_value * tp_mult)
                        else:
                            sl_price = current_price + (atr_value * sl_mult)
                            tp_price = current_price - (atr_value * tp_mult)

                if not sl_price:
                    sl_pct = self.config.get_stop_loss_pct()
                    tp_pct = self.config.get_take_profit_pct()
                    sl_price = current_price * (1 - sl_pct) if final_decision == 'LONG' else current_price * (1 + sl_pct)
                    tp_price = current_price * (1 + tp_pct) if final_decision == 'LONG' else current_price * (1 - tp_pct)

                quantity = calculate_position_size(broker.get_usdt_balance(), self.config.get_risk_pct(), current_price, sl_price, mexc_symbol)

                if quantity > 0:
                    side = "BUY" if final_decision == "LONG" else "SELL"
                    order = broker.place_order(mexc_symbol, side, "MARKET", quantity, current_price)
                    if order and order.get('status') == 'FILLED':
                        tid = record_trade(final_decision, 'PENDING', current_price, quantity, signals, regime, db_file=active_db_path)
                        active_trades[tid] = {'sl': sl_price, 'tp': tp_price, 'side': final_decision, 'quantity': quantity}

            # --- LEARNING ---
            if learning_enabled and meta_agent and i % 100 == 0:
                # We use a larger interval for MetaAgent as it is heavier
                meta_agent.optimize_strategy()
                echo_analyzer.refresh_cache()

            # --- TRACKING ---
            total_equity = broker.get_usdt_balance()
            wallet = broker._read_wallet()
            for asset, qty in wallet.get('assets', {}).items():
                total_equity += qty * current_price
            equity_curve.append(total_equity)

        # --- REPORTING ---
        final_balance = equity_curve[-1] if equity_curve else 10000.0
        initial_balance = 10000.0
        total_return = ((final_balance / initial_balance) - 1) * 100

        peak = pd.Series(equity_curve).expanding().max()
        drawdown = (pd.Series(equity_curve) - peak) / peak
        max_dd = drawdown.min() * 100

        with sqlite3.connect(active_db_path) as conn:
            res = pd.read_sql_query("SELECT outcome FROM trade_log WHERE outcome != 'PENDING'", conn)
            wr = (len(res[res['outcome'] == 'WIN']) / len(res)) * 100 if not res.empty else 0
            num_trades = len(res)

        return {
            "total_return": total_return,
            "max_drawdown": max_dd,
            "win_rate": wr,
            "num_trades": num_trades,
            "final_balance": final_balance,
            "equity_curve": equity_curve
        }
