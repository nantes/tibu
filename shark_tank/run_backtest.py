import pandas as pd
import numpy as np
import logging
import os
import sqlite3
import sys
from datetime import datetime
from tqdm import tqdm

# Asegurar que el root del proyecto está en el path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Importar componentes de TIBURÓN-01
from src.config.manager import ConfigManager
from src.config.logger import setup_logger
from src.data.context import MarketDataContext
from src.analysis import AnalysisEngine
from src.strategies import STRATEGY_MAP
from src.signals.technical import get_technical_signal
from src.signals.vision import get_vision_signal
from src.signals.fear_greed import get_fear_greed_signal
from src.volatility.analyzer import get_normalized_atr, get_volatility_signal
from src.market_regime.detector import detect_market_regime
from src.broker.simulation_broker import SimulationBroker
from src.risk.position_sizer import calculate_position_size
from src.trade_recorder.recorder import record_trade, update_trade_outcome
from src.database.manager import initialize_database
from src.signals.echo import EchoAnalyzer
from src.learning.optimizer import adjust_weights

# Configuración de rutas y archivos
BACKTEST_DB = "data/backtest_lair.db"
MASTER_DATA_PATH = "shark_tank/data/bitcoin_master_backtest.csv"

def setup_backtest_environment():
    """Prepara el entorno para un backtest limpio."""
    if not os.path.exists("data"):
        os.makedirs("data")

    if os.path.exists(BACKTEST_DB):
        os.remove(BACKTEST_DB)

    # Redirigir la DB global a la de backtest temporalmente
    import src.database.manager
    import src.signals.echo
    import src.learning.optimizer
    import src.trade_recorder.recorder
    import src.broker.position_manager

    src.database.manager.DB_FILE = BACKTEST_DB
    src.signals.echo.DB_FILE = BACKTEST_DB
    src.learning.optimizer.DB_FILE = BACKTEST_DB
    src.trade_recorder.recorder.DB_FILE = BACKTEST_DB
    src.broker.position_manager.DB_FILE = BACKTEST_DB

    initialize_database(BACKTEST_DB)
    setup_logger()
    logger = logging.getLogger(__name__)
    # Silenciar logs ruidosos para el backtest
    logging.getLogger('src.data.context').setLevel(logging.WARNING)
    logging.getLogger('src.signals').setLevel(logging.WARNING)

    logger.info(f"Entorno de backtest inicializado con DB: {BACKTEST_DB}")
    return logger

class LLMMock:
    def get_llm_signal(self, context):
        tech = context.get('technical_signal', 0)
        sent = context.get('sentiment_score', 0)
        if tech > 0 and sent > 0: return {"decision": "LONG", "confidence": 0.8}
        if tech < 0 and sent < 0: return {"decision": "SHORT", "confidence": 0.8}
        return {"decision": "NEUTRAL", "confidence": 1.0}

def run_backtest():
    logger = setup_backtest_environment()
    config = ConfigManager()

    # 1. Cargar Datos Maestros
    if not os.path.exists(MASTER_DATA_PATH):
        logger.critical(f"Archivo de datos maestro no encontrado: {MASTER_DATA_PATH}. Aborta.")
        return

    df = pd.read_csv(MASTER_DATA_PATH, index_col=0, parse_dates=True)
    df.index = pd.to_datetime(df.index)
    logger.info(f"Océano histórico cargado: {len(df)} velas.")

    # 2. Inicializar Órganos
    # Resetear el wallet de simulación para el backtest
    wallet_file = config.get_simulation_wallet_path()
    if os.path.exists(wallet_file):
        os.remove(wallet_file)

    broker = SimulationBroker()
    echo_analyzer = EchoAnalyzer(similarity_threshold=config.get_echo_similarity_threshold(), db_file=BACKTEST_DB)
    llm_mock = LLMMock()

    # Parámetros de estrategia y configuración dinámica
    strategy_config = config.get_strategy_config()
    strategy_name = strategy_config.get("name", "ConfluenceStrategy")
    strategy_class = STRATEGY_MAP.get(strategy_name)

    atr_length = config.get_atr_length()
    sma_short, sma_long = config.get_sma_periods()
    regime_threshold = config.get_threshold_pct()

    logger.info(f"Configuración Dinámica: ATR={atr_length}, SMA_L={sma_long}, SMA_S={sma_short}, RegimeThreshold={regime_threshold}")

    # 3. Pre-cálculos Vectorizados
    logger.info("⚡ Iniciando pre-cálculos vectorizados...")
    import pandas_ta as ta

    # Calcular indicadores usando parámetros del config
    df.ta.sma(length=sma_short, append=True)
    df.ta.sma(length=sma_long, append=True)
    df.ta.rsi(length=14, append=True) # RSI suele ser fijo en 14, pero podríamos parametrizarlo si estuviera en config
    df.ta.bbands(length=20, append=True)
    df.ta.atr(length=atr_length, append=True)

    # Nombres dinámicos de columnas generados por pandas_ta
    col_sma_short = f"SMA_{sma_short}"
    col_sma_long = f"SMA_{sma_long}"
    col_atr = f"ATRr_{atr_length}"

    # Verificación básica
    if col_atr not in df.columns:
        logger.warning(f"Columna ATR esperada {col_atr} no generada. pandas-ta generó: {[c for c in df.columns if 'ATR' in c]}")

    # Mapeo de nombres para compatibilidad con código legado que espera ciertos nombres,
    # aunque idealmente deberíamos usar las variables dinámicas.
    # Para el análisis técnico (get_technical_signal), a veces espera nombres específicos si no se pasan en params.
    # Pero aquí mantenemos los nombres generados y nos aseguramos de usarlos correctamente.

    # Nota: Si get_technical_signal espera "SMA_50" hardcoded y cambiamos a "SMA_55", podría fallar si no es lo suficientemente inteligente.
    # Revisando memory: "get_technical_signal checks if column names exist...".

    logger.info("Pre-cálculos completados.")

    # 4. Bucle de Simulación
    equity_curve = []

    # Necesitamos suficientes datos para el SMA largo
    start_idx = sma_long
    mexc_symbol = "BTCUSDT"

    # Estado local para rastrear trades pendientes y sus SL/TP
    active_trades = {} # trade_id -> {sl, tp, side, quantity}

    for i in tqdm(range(start_idx, len(df)), desc="Simulando Caza"):
        current_row = df.iloc[i]
        historical_slice = df.iloc[i-sma_long : i+1] # Ajustado al SMA largo
        current_price = current_row['close']

        # --- GESTIÓN DE SALIDA (SL/TP) ---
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
                # Ejecutar salida en broker (spot sim: vender lo comprado o comprar lo vendido)
                exit_side = 'SELL' if trade['side'] == 'LONG' else 'BUY'
                broker.place_order(mexc_symbol, exit_side, "MARKET", trade['quantity'], current_price)
                update_trade_outcome(tid, outcome, db_file=BACKTEST_DB)
                echo_analyzer.refresh_cache()
                del active_trades[tid]

        # --- ANÁLISIS Y DECISIÓN ---
        context = MarketDataContext(historical_slice, pair_symbol=mexc_symbol, precompute=False)
        regime = detect_market_regime(context, sma_long, regime_threshold)
        weights = config.get_weights_for_regime(regime)

        signals = {}
        # Pasamos params optimizados que pueden contener longitudes específicas si es necesario
        signals['technical'] = get_technical_signal(context, config.get_optimized_parameters(regime))

        sent_val = current_row.get('sentiment_balance_total', 0)
        signals['sentiment'] = {
            'fused_score': sent_val,
            'signal': 1 if sent_val > 0.5 else (-1 if sent_val < -0.5 else 0),
            'frenzy_mode_active': abs(sent_val) > 2.0
        }

        signals['onchain'] = 1 if current_row.get('exchange_inflow', 0) < current_row.get('exchange_outflow', 0) else -1
        signals['derivatives'] = 1 if current_row.get('funding_rates_aggregated', 0) < 0 else 0

        # Volatility
        natr = get_normalized_atr(context)
        signals['volatility'] = get_volatility_signal(natr, 0.5, 5.0)

        signals['vision'] = get_vision_signal(context)
        signals['llm'] = 1 if llm_mock.get_llm_signal({"technical_signal": signals['technical'], "sentiment_score": sent_val})['decision'] == 'LONG' else 0
        signals['fear_greed'] = get_fear_greed_signal(current_row.get('fear_greed', 50))

        # Ecosystem
        btc_change = (current_row['close'] / df.iloc[i-1]['close']) - 1
        eth_change = (current_row['ethereum_close'] / df.iloc[i-1]['ethereum_close']) - 1
        signals['ecosystem'] = 1 if (btc_change > 0 and eth_change > 0) else (0 if btc_change * eth_change >= 0 else -1)
        signals['microstructure'] = 0

        strategy_instance = strategy_class(
            weights=weights,
            echo_analyzer=echo_analyzer,
            ecosystem_analyzer=None,
            **strategy_config.get("params", {})
        )
        final_decision = strategy_instance.analyze(signals)

        # --- EJECUCIÓN DE ENTRADA ---
        if final_decision in ['LONG', 'SHORT'] and not active_trades:
            sl_price, tp_price = None, None

            if config.use_dynamic_risk():
                atr_value = current_row.get(col_atr, 0)
                if atr_value > 0:
                    sl_mult = config.get_sl_atr_multiplier()
                    tp_mult = config.get_tp_atr_multiplier()
                    if final_decision == 'LONG':
                        sl_price = current_price - (atr_value * sl_mult)
                        tp_price = current_price + (atr_value * tp_mult)
                    else:
                        sl_price = current_price + (atr_value * sl_mult)
                        tp_price = current_price - (atr_value * tp_mult)

                    logger.info(f"Riesgo Dinámico (ATR) en Backtest: SL={sl_price:.2f}, TP={tp_price:.2f} (ATR={atr_value:.2f})")

            if not sl_price:
                sl_pct = config.get_stop_loss_pct()
                tp_pct = config.get_take_profit_pct()
                sl_price = current_price * (1 - sl_pct) if final_decision == 'LONG' else current_price * (1 + sl_pct)
                tp_price = current_price * (1 + tp_pct) if final_decision == 'LONG' else current_price * (1 - tp_pct)

            quantity = calculate_position_size(broker.get_usdt_balance(), config.get_risk_pct(), current_price, sl_price, mexc_symbol)

            if quantity > 0:
                side = "BUY" if final_decision == "LONG" else "SELL"
                order = broker.place_order(mexc_symbol, side, "MARKET", quantity, current_price)
                if order and order.get('status') == 'FILLED':
                    tid = record_trade(final_decision, 'PENDING', current_price, quantity, signals, regime, db_file=BACKTEST_DB)
                    active_trades[tid] = {'sl': sl_price, 'tp': tp_price, 'side': final_decision, 'quantity': quantity}

        # Aprendizaje
        if i % 50 == 0:
            adjust_weights()
            echo_analyzer.refresh_cache()

        # Calcular Equity (Balance + PnL no realizado)
        total_equity = broker.get_usdt_balance()
        # En esta simulación spot simplificada, el equity incluye el valor de los activos
        wallet = broker._read_wallet()
        for asset, qty in wallet.get('assets', {}).items():
            total_equity += qty * current_price

        equity_curve.append(total_equity)

    # 5. Informe Final
    logger.info("--- INFORME DE BATALLA FINAL ---")
    initial_balance = 10000.0
    final_balance = equity_curve[-1]
    total_return = ((final_balance / initial_balance) - 1) * 100

    peak = pd.Series(equity_curve).expanding().max()
    drawdown = (pd.Series(equity_curve) - peak) / peak
    max_dd = drawdown.min() * 100

    with sqlite3.connect(BACKTEST_DB) as conn:
        res = pd.read_sql_query("SELECT outcome FROM trade_log WHERE outcome != 'PENDING'", conn)
        wr = (len(res[res['outcome'] == 'WIN']) / len(res)) * 100 if not res.empty else 0
        num_trades = len(res)

    print(f"\n{'MÉTRICA':<25} | {'VALOR':<20}")
    print(f"{'-'*25}-+-{'-'*20}")
    print(f"{'Retorno Total':<25} | {total_return:.2f}%")
    print(f"{'Máximo Drawdown':<25} | {max_dd:.2f}%")
    print(f"{'Win Rate':<25} | {wr:.2f}%")
    print(f"{'Número de Trades':<25} | {num_trades}")
    print(f"{'Balance Final':<25} | {final_balance:.2f} USDT")
    print(f"{'-'*25}-+-{'-'*20}\n")

if __name__ == "__main__":
    run_backtest()
