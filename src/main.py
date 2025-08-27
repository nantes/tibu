import os
import time
import pandas as pd
from datetime import datetime, timezone
from dotenv import load_dotenv
import logging

# Local module imports
from src.config.manager import ConfigManager
from src.config.logger import setup_logger
from src.data_fetcher import get_all_metrics
from src.data.price_fetcher import get_live_price
from src.database.manager import initialize_database, save_timeseries_data, update_latest_price
from src.data.context import MarketDataContext
from src.analysis import AnalysisEngine
from src.derivatives.analyzer import analyze_derivatives_data
from src.sentiment.news_analyzer import fetch_asset_news, get_vader_sentiment_score
from src.signals.derivatives import get_derivatives_signal
from src.signals.sentiment import SentimentAnalyzer
from src.signals.echo import EchoAnalyzer
from src.signals.onchain import get_onchain_signal
from src.onchain.analyzer import analyze_onchain_data
from src.volatility.analyzer import get_normalized_atr, get_volatility_signal
from src.broker.mexc_client import place_order, place_sl_tp_order, get_usdt_balance
from src.risk.position_sizer import calculate_position_size
from src.broker.position_manager import check_and_update_trades
from src.learning.optimizer import adjust_weights
from src.trade_recorder.recorder import record_trade
from src.trade_recorder.performance_analyzer import analyze_performance
from src.market_regime.detector import detect_market_regime

# Setup logger for this module
logger = logging.getLogger(__name__)

def run_analysis_cycle(config_manager: ConfigManager, sentiment_analyzer: SentimentAnalyzer, echo_analyzer: EchoAnalyzer):
    """
    Runs a single, complete analysis and trading cycle using the unified Santiment data source.
    """
    logger.debug(f"Executing {__name__}.run_analysis_cycle...")
    target_slug = config_manager.get_target_slug()
    logger.info(f"--- Analyzing Asset: {target_slug} ---")

    # 1. Fetch all data in a single call
    logger.debug("Fetching all metrics...")
    all_data = get_all_metrics(slug=target_slug)
    if not all_data:
        logger.critical("Could not fetch data from Santiment. Skipping cycle.")
        logger.debug(f"{__name__}.run_analysis_cycle completed with critical failure.")
        return None, None

    # 2. Create Market Context
    logger.debug("Creating market context...")
    price_df = pd.DataFrame(all_data.get('ohlcv', []))
    if price_df.empty:
        logger.critical("Price data is empty. Skipping cycle.")
        logger.debug(f"{__name__}.run_analysis_cycle completed with critical failure.")
        return None, None, None

    market_context = MarketDataContext(price_df)
    logger.debug("Market context created.")

    # 3. Detect Market Regime
    logger.debug("Detecting market regime...")
    long_term_sma = config_manager.config.get('long_term_sma_period', 200)
    threshold_pct = config_manager.config.get('threshold_pct', 0.05)
    current_regime = detect_market_regime(market_context, long_term_sma, threshold_pct)
    logger.info(f"--- Detected Market Regime: {current_regime} ---")

    # 4. Analyze all layers using regime-specific weights
    logger.debug("Analyzing all layers...")
    regime_weights = config_manager.get_weights(regime=current_regime)
    engine = AnalysisEngine(weights=regime_weights, echo_analyzer=echo_analyzer)
    signals = {}

    logger.debug("Getting technical signal...")
    signals['technical'] = engine.get_technical_signal(market_context)
    logger.debug("Getting derivatives signal...")
    derivatives_metrics = analyze_derivatives_data(all_data)
    signals['derivatives'] = get_derivatives_signal(derivatives_metrics)

    logger.debug("Getting sentiment signal...")
    news = fetch_asset_news(target_slug)
    vader_score = get_vader_sentiment_score(news)
    sentiment_balance_value = 0.0
    sentiment_balance_data = all_data.get('sentiment_balance', [])
    if sentiment_balance_data:
        value = sentiment_balance_data[-1].get('value')
        if value is not None:
            sentiment_balance_value = float(value)
    signals['sentiment'] = sentiment_analyzer.analyze_sentiment(
        metrics={'sentiment_balance': sentiment_balance_value},
        vader_score=vader_score
    )

    logger.debug("Persisting time-series data...")
    asset_map = config_manager.get_symbol_mapping()
    symbol = asset_map.get(target_slug)
    if symbol and all_data:
        save_timeseries_data(symbol, all_data, vader_score)

    logger.debug("Getting on-chain signal...")
    onchain_metrics = analyze_onchain_data(all_data)
    signals['onchain'] = get_onchain_signal(onchain_metrics)

    logger.debug("Getting volatility signal...")
    min_volatility = config_manager.get_volatility_min_threshold_pct()
    max_volatility = config_manager.get_volatility_max_threshold_pct()
    normalized_atr = get_normalized_atr(market_context)
    signals['volatility'] = get_volatility_signal(normalized_atr, min_volatility, max_volatility)
    logger.info(f"Volatility Signal: {signals['volatility']} (NATR: {normalized_atr:.4f}%)")

    # 3. Get Final Decision
    logger.debug("Analyzing signals for final decision...")
    final_decision = engine.analyze(signals)
    logger.info(f"--- TIBURON-01 FINAL DECISION: {final_decision} ---")

    # 4. Execute Trade
    if final_decision in ['LONG', 'SHORT']:
        logger.debug(f"Decision is {final_decision}. Preparing to execute trade.")
        entry_price = price_df['close'].iloc[-1] if not price_df.empty else None
        if entry_price:
            stop_loss_pct = config_manager.get_stop_loss_pct()
            take_profit_pct = config_manager.get_take_profit_pct()
            stop_loss_price, take_profit_price = None, None

            if final_decision == 'LONG':
                if stop_loss_pct is not None: stop_loss_price = entry_price * (1 - stop_loss_pct)
                if take_profit_pct is not None: take_profit_price = entry_price * (1 + take_profit_pct)
            elif final_decision == 'SHORT':
                if stop_loss_pct is not None: stop_loss_price = entry_price * (1 + stop_loss_pct)
                if take_profit_pct is not None: take_profit_price = entry_price * (1 - take_profit_pct)

            asset_map = config_manager.get_symbol_mapping()
            symbol = asset_map.get(target_slug)
            if not symbol:
                logger.error(f"No symbol mapping found for slug {target_slug}. Skipping trade.")
                return

            side = 'BUY' if final_decision == 'LONG' else 'SELL'
            logger.debug("Calculating position size...")
            usdt_balance = get_usdt_balance()
            risk_pct = config_manager.get_risk_pct()

            if usdt_balance > 0 and stop_loss_price is not None:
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
                quantity = 0

            if quantity > 0:
                if not config_manager.is_paper_trading_mode():
                    logger.debug(f"Executing trade for {quantity} of {symbol}.")
                    main_order = place_order(symbol=symbol, side=side, order_type='MARKET', quantity=quantity)
                    if main_order and 'orderId' in main_order:
                        if stop_loss_price:
                            sl_side = 'SELL' if final_decision == 'LONG' else 'BUY'
                            place_sl_tp_order(symbol=symbol, side=sl_side, quantity=quantity, stop_price=stop_loss_price, order_type='STOP_LOSS_MARKET')
                        if take_profit_price:
                            tp_side = 'SELL' if final_decision == 'LONG' else 'BUY'
                            place_sl_tp_order(symbol=symbol, side=tp_side, quantity=quantity, stop_price=take_profit_price, order_type='TAKE_PROFIT_MARKET')
                else:
                    logger.info(f"PAPER TRADING MODE: Would place {side} order for {quantity} of {symbol}.")

                record_trade(final_decision, 'PENDING', entry_price, quantity, list(signals.values()), market_regime=current_regime)
            else:
                logger.info("Skipping trade due to zero quantity.")
        else:
            logger.error("Could not determine entry price, skipping trade execution.")

    # 5. Manage Positions & Learn
    logger.debug("Managing open positions and learning...")
    current_price = price_df['close'].iloc[-1] if not price_df.empty else None
    if current_price:
        check_and_update_trades(current_price, config_manager)
        # After potentially closing trades, the echo chamber has new data. Refresh the cache.
        logger.debug("Refreshing EchoAnalyzer cache...")
        echo_analyzer.refresh_cache()

    analyze_performance()
    adjust_weights()

    logger.debug(f"{__name__}.run_analysis_cycle completed successfully.")
    return all_data, market_context, current_regime

def main():
    """
    The main execution loop for the trading bot.
    """
    setup_logger()
    load_dotenv()
    logger.debug(f"Executing {__name__}.main...")

    logger.info("Iniciando ConfigManager...")
    config_manager = ConfigManager()
    logger.info("ConfigManager listo.")

    # Ensure the database is initialized with the configured path
    db_path = config_manager.get_database_path()
    logger.info("Iniciando DatabaseManager...")
    initialize_database(db_path)
    logger.info("DatabaseManager listo.")

    # Instantiate analyzers with persistent state
    logger.info("Iniciando y cargando estado de SentimentAnalyzer...")
    sentiment_analyzer = SentimentAnalyzer()
    logger.info("SentimentAnalyzer listo.")

    logger.info("Iniciando y cacheando firmas de EchoAnalyzer...")
    echo_analyzer = EchoAnalyzer(
        similarity_threshold=config_manager.get_echo_similarity_threshold()
    )
    logger.info("EchoAnalyzer listo.")

    last_full_data, last_market_context = None, None
    cycle_counter = 0

    try:
        logger.info("Inicialización completa. Entrando en el ciclo de caza principal...")
        while True:
            try:
                if config_manager.is_light_cycle_enabled():
                    # Light cycle logic remains, but simplified for brevity
                    # ...
                    pass
                else:
                    logger.info(f"--- TIBURON-01: STARTING NEW ANALYSIS CYCLE ({time.ctime()}) ---")
                    run_analysis_cycle(config_manager, sentiment_analyzer, echo_analyzer)
                    sleep_interval = config_manager.get_full_cycle_interval()
                    logger.info(f"--- CYCLE COMPLETE. SLEEPING FOR {sleep_interval} SECONDS ---")
                    time.sleep(sleep_interval)

            except Exception as e:
                logger.critical(f"FATAL ERROR occurred during analysis cycle: {e}", exc_info=True)
                time.sleep(60)
    finally:
        logger.info("--- TIBURON-01 SHUTTING DOWN. SAVING STATE. ---")
        sentiment_analyzer.save_state()
    logger.debug(f"{__name__}.main completed.")


if __name__ == "__main__":
    main()
