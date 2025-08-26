# Forcing a recompile to clear any stale .pyc files.
import os
import time
import pandas as pd
from datetime import datetime, timezone
from dotenv import load_dotenv

# Local module imports
from src.config.manager import ConfigManager
from src.data_fetcher import get_all_metrics
from src.data.price_fetcher import get_live_price
from src.database.manager import initialize_database, save_timeseries_data, update_latest_price
from src.data.context import MarketDataContext
from src.analysis import AnalysisEngine
from src.derivatives.analyzer import analyze_derivatives_data
from src.sentiment.news_analyzer import fetch_asset_news, get_vader_sentiment_score
from src.signals.derivatives import get_derivatives_signal
from src.signals.sentiment import SentimentAnalyzer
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

def run_analysis_cycle(config_manager: ConfigManager, sentiment_analyzer: SentimentAnalyzer):
    """
    Runs a single, complete analysis and trading cycle using the unified Santiment data source.
    """
    target_slug = config_manager.get_target_slug() # Updated to get slug
    print(f"--- Analyzing Asset: {target_slug} ---")

    # 1. Fetch all data in a single call
    all_data = get_all_metrics(slug=target_slug)
    if not all_data:
        print("CRITICAL ERROR: Could not fetch data from Santiment. Skipping cycle.")
        return None, None

    # 2. Create Market Context
    price_df = pd.DataFrame(all_data.get('ohlcv', []))
    if price_df.empty:
        print("CRITICAL ERROR: Price data is empty. Skipping cycle.")
        return None, None, None

    market_context = MarketDataContext(price_df)

    # 3. Detect Market Regime
    long_term_sma = config_manager.config.get('long_term_sma_period', 200)
    threshold_pct = config_manager.config.get('threshold_pct', 0.05)
    current_regime = detect_market_regime(market_context, long_term_sma, threshold_pct)
    print(f"--- Detected Market Regime: {current_regime} ---")

    # 4. Analyze all layers using regime-specific weights
    regime_weights = config_manager.get_weights(regime=current_regime)
    engine = AnalysisEngine(weights=regime_weights)
    signals = {}

    # Technical Analysis
    signals['technical'] = engine.get_technical_signal(market_context)

    # Derivatives Analysis
    derivatives_metrics = analyze_derivatives_data(all_data)
    signals['derivatives'] = get_derivatives_signal(derivatives_metrics)

    # Sentiment Analysis
    news = fetch_asset_news(target_slug)
    vader_score = get_vader_sentiment_score(news)
    # The new analyzer uses the raw 'all_data' dictionary, but we need to extract the metric first.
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

    # Persist all fetched and calculated data
    asset_map = config_manager.get_symbol_mapping()
    symbol = asset_map.get(target_slug)
    if symbol and all_data:
        save_timeseries_data(symbol, all_data, vader_score)

    # On-chain Analysis
    onchain_metrics = analyze_onchain_data(all_data)
    signals['onchain'] = get_onchain_signal(onchain_metrics)

    # Volatility Analysis
    min_volatility = config_manager.get_volatility_min_threshold_pct()
    max_volatility = config_manager.get_volatility_max_threshold_pct()
    normalized_atr = get_normalized_atr(market_context)
    signals['volatility'] = get_volatility_signal(normalized_atr, min_volatility, max_volatility)
    print(f"Volatility Signal: {signals['volatility']} (NATR: {normalized_atr:.4f}%)")


    # 3. Get Final Decision
    final_decision = engine.analyze(signals)
    print(f"--- TIBURON-01 FINAL DECISION: {final_decision} ---")

    # 4. Execute Trade
    if final_decision in ['LONG', 'SHORT']:
        entry_price = price_df['close'].iloc[-1] if not price_df.empty else None
        if entry_price:
            stop_loss_pct = config_manager.get_stop_loss_pct()
            take_profit_pct = config_manager.get_take_profit_pct()

            stop_loss_price = None
            take_profit_price = None

            if final_decision == 'LONG':
                if stop_loss_pct is not None:
                    stop_loss_price = entry_price * (1 - stop_loss_pct)
                if take_profit_pct is not None:
                    take_profit_price = entry_price * (1 + take_profit_pct)
            elif final_decision == 'SHORT':
                if stop_loss_pct is not None:
                    stop_loss_price = entry_price * (1 + stop_loss_pct)
                if take_profit_pct is not None:
                    take_profit_price = entry_price * (1 - take_profit_pct)

            # TODO: Make quantity and symbol mapping dynamic
            # Get symbol from mapping
            asset_map = config_manager.get_symbol_mapping()
            symbol = asset_map.get(target_slug)

            if not symbol:
                print(f"ERROR: No symbol mapping found for slug {target_slug}. Skipping trade.")
                return

            # TODO: Make quantity dynamic
            quantity = 0.001
            side = 'BUY' if final_decision == 'LONG' else 'SELL'

            if not config_manager.is_paper_trading_mode():
                main_order = place_order(symbol=symbol, side=side, order_type='MARKET', quantity=quantity)
                if main_order and 'orderId' in main_order:
                    if stop_loss_price:
                        sl_side = 'SELL' if final_decision == 'LONG' else 'BUY'
                        place_sl_tp_order(symbol=symbol, side=sl_side, quantity=quantity, stop_price=stop_loss_price, order_type='STOP_LOSS_MARKET')
                    if take_profit_price:
                        tp_side = 'SELL' if final_decision == 'LONG' else 'BUY'
                        place_sl_tp_order(symbol=symbol, side=tp_side, quantity=quantity, stop_price=take_profit_price, order_type='TAKE_PROFIT_MARKET')
            else:
                print(f"PAPER TRADING MODE: Would place {side} order for {quantity} of {symbol}.")
                if stop_loss_price:
                    print(f"PAPER TRADING MODE: Would place STOP_LOSS_MARKET order at {stop_loss_price}.")
                if take_profit_price:
                    print(f"PAPER TRADING MODE: Would place TAKE_PROFIT_MARKET order at {take_profit_price}.")

            record_trade(final_decision, 'PENDING', entry_price, quantity, list(signals.values()), market_regime=current_regime)
            # Define Stop Loss (e.g., 2% away from entry price)
            stop_loss_pct = 0.02
            if side == 'BUY':
                stop_loss_price = entry_price * (1 - stop_loss_pct)
            else: # SHORT
                stop_loss_price = entry_price * (1 + stop_loss_pct)

            # Get Balance and Calculate Position Size
            usdt_balance = get_usdt_balance()
            risk_pct = config_manager.get_risk_pct()

            if usdt_balance > 0:
                quantity = calculate_position_size(
                    account_balance_usdt=usdt_balance,
                    risk_per_trade_pct=risk_pct,
                    entry_price=entry_price,
                    stop_loss_price=stop_loss_price,
                    symbol=symbol
                )
                print(f"Calculated position size: {quantity} {symbol.replace('USDT', '')}")
            else:
                print("Could not retrieve USDT balance or balance is zero. Cannot calculate position size.")
                quantity = 0 # Skip trade if balance is not available

            if quantity > 0:
                if not config_manager.is_paper_trading_mode():
                    place_order(symbol=symbol, side=side, order_type='MARKET', quantity=quantity)
                else:
                    print(f"PAPER TRADING MODE: Would place {side} order for {quantity} of {symbol}.")
                record_trade(final_decision, 'PENDING', entry_price, quantity, list(signals.values()), market_regime=current_regime)
            else:
                print("Skipping trade due to zero quantity.")
        else:
            print("Could not determine entry price, skipping trade execution.")

    # 5. Manage Positions & Learn
    current_price = price_df['close'].iloc[-1] if not price_df.empty else None
    if current_price:
        check_and_update_trades(current_price, config_manager)

    analyze_performance()
    adjust_weights() # No longer needs config_manager passed directly

    return all_data, market_context, current_regime

def run_light_analysis_cycle(config_manager: ConfigManager, last_full_data: dict, last_market_context: MarketDataContext, sentiment_analyzer: SentimentAnalyzer):
    """
    Runs a high-frequency, lightweight analysis cycle using cached data and a live price feed.
    """
    target_slug = config_manager.get_target_slug()
    asset_map = config_manager.get_symbol_mapping()
    symbol = asset_map.get(target_slug)

    if not symbol:
        print(f"ERROR: No symbol mapping found for slug {target_slug}. Skipping light cycle.")
        return

    # 1. Get live price
    live_price = get_live_price(symbol)
    if not live_price or live_price == 0.0:
        print("CRITICAL ERROR: Could not fetch live price. Skipping light cycle.")
        return

    print(f"--- Light Cycle Update for {symbol}: Live Price is ${live_price:.2f} ---")

    # Persist the latest price
    current_timestamp = int(datetime.now(timezone.utc).timestamp())
    update_latest_price(current_timestamp, symbol, live_price)

    # 2. Update technical context

    # Create a new row for the live price. We need to make sure the columns match the original DataFrame.
    # The original ohlcv format is: {'datetime', 'open', 'high', 'low', 'close'}
    # For a live tick, we can assume open, high, low, and close are all the same.
    new_price_row = {
        'datetime': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        'open': live_price,
        'high': live_price,
        'low': live_price,
        'close': live_price
    }

    # Append new row and create new context
    updated_price_df = pd.concat([last_market_context.price_df, pd.DataFrame([new_price_row])], ignore_index=True)
    market_context = MarketDataContext(updated_price_df)

    # 3. Detect Market Regime for Light Cycle
    long_term_sma = config_manager.config.get('long_term_sma_period', 200)
    threshold_pct = config_manager.config.get('threshold_pct', 0.05)
    current_regime = detect_market_regime(market_context, long_term_sma, threshold_pct)
    print(f"--- Detected Light Cycle Market Regime: {current_regime} ---")

    # 4. Analyze all layers using regime-specific weights
    regime_weights = config_manager.get_weights(regime=current_regime)
    engine = AnalysisEngine(weights=regime_weights)
    signals = {}

    # Use updated technical signal
    signals['technical'] = engine.get_technical_signal(market_context)

    # Reuse stale data for other signals
    derivatives_metrics = analyze_derivatives_data(last_full_data)
    signals['derivatives'] = get_derivatives_signal(derivatives_metrics)

    news = fetch_asset_news(target_slug)
    vader_score = get_vader_sentiment_score(news)
    # The new analyzer uses the raw 'all_data' dictionary, but we need to extract the metric first.
    sentiment_balance_value = 0.0
    sentiment_balance_data = last_full_data.get('sentiment_balance', [])
    if sentiment_balance_data:
        value = sentiment_balance_data[-1].get('value')
        if value is not None:
            sentiment_balance_value = float(value)

    signals['sentiment'] = sentiment_analyzer.analyze_sentiment(
        metrics={'sentiment_balance': sentiment_balance_value},
        vader_score=vader_score
    )

    onchain_metrics = analyze_onchain_data(last_full_data)
    signals['onchain'] = get_onchain_signal(onchain_metrics)

    min_volatility = config_manager.get_volatility_min_threshold_pct()
    max_volatility = config_manager.get_volatility_max_threshold_pct()
    normalized_atr = get_normalized_atr(market_context) # Recalculate with new price
    signals['volatility'] = get_volatility_signal(normalized_atr, min_volatility, max_volatility)
    print(f"Volatility Signal: {signals['volatility']} (NATR: {normalized_atr:.4f}%)")

    # 4. Get Final Decision
    final_decision = engine.analyze(signals)
    print(f"--- TIBURON-01 LIGHT DECISION: {final_decision} ---")

    # 5. Execute Trade (logic is identical to full cycle, could be refactored)
    if final_decision in ['LONG', 'SHORT']:
        entry_price = live_price
        stop_loss_pct = config_manager.get_stop_loss_pct()
        take_profit_pct = config_manager.get_take_profit_pct()

        stop_loss_price = None
        take_profit_price = None

        if final_decision == 'LONG':
            if stop_loss_pct is not None:
                stop_loss_price = entry_price * (1 - stop_loss_pct)
            if take_profit_pct is not None:
                take_profit_price = entry_price * (1 + take_profit_pct)
        elif final_decision == 'SHORT':
            if stop_loss_pct is not None:
                stop_loss_price = entry_price * (1 + stop_loss_pct)
            if take_profit_pct is not None:
                take_profit_price = entry_price * (1 - take_profit_pct)

        quantity = 0.001 # Placeholder
        side = 'BUY' if final_decision == 'LONG' else 'SELL'

        if not config_manager.is_paper_trading_mode():
            # NOTE: This section is duplicated. Could be refactored into an execution_handler.
            main_order = place_order(symbol=symbol, side=side, order_type='MARKET', quantity=quantity)
            if main_order and 'orderId' in main_order:
                 if stop_loss_price:
                        sl_side = 'SELL' if final_decision == 'LONG' else 'BUY'
                        place_sl_tp_order(symbol=symbol, side=sl_side, quantity=quantity, stop_price=stop_loss_price, order_type='STOP_LOSS_MARKET')
                 if take_profit_price:
                        tp_side = 'SELL' if final_decision == 'LONG' else 'BUY'
                        place_sl_tp_order(symbol=symbol, side=tp_side, quantity=quantity, stop_price=take_profit_price, order_type='TAKE_PROFIT_MARKET')
        else:
            print(f"PAPER TRADING MODE: Would place {side} order for {quantity} of {symbol}.")
            if stop_loss_price:
                print(f"PAPER TRADING MODE: Would place STOP_LOSS_MARKET order at {stop_loss_price}.")
            if take_profit_price:
                print(f"PAPER TRADING MODE: Would place TAKE_PROFIT_MARKET order at {take_profit_price}.")

        record_trade(final_decision, 'PENDING', entry_price, quantity, list(signals.values()), market_regime=current_regime)

    # 6. Manage Positions
    check_and_update_trades(live_price, config_manager)


def main():
    """
    The main execution loop for the trading bot.
    """
    load_dotenv()
    config_manager = ConfigManager()
    initialize_database()

    # Instantiate the sentiment analyzer, which will hold its own state
    sentiment_analyzer = SentimentAnalyzer()

    # State variables to hold the results of the last full analysis
    last_full_data = None
    last_market_context = None
    cycle_counter = 0

    while True:
        is_light_cycle_enabled = config_manager.is_light_cycle_enabled()

        try:
            if is_light_cycle_enabled:
                light_cycles_per_full = config_manager.get_light_cycles_per_full_cycle()

                # Determine if it's time for a full cycle
                if cycle_counter % light_cycles_per_full == 0:
                    print(f"\n--- TIBURON-01: STARTING NEW FULL ANALYSIS CYCLE ({time.ctime()}) ---")
                    # Pass the single sentiment_analyzer instance to the cycle function
                    full_data, market_context, _ = run_analysis_cycle(config_manager, sentiment_analyzer)
                    if full_data and market_context:
                        last_full_data = full_data
                        last_market_context = market_context
                        # After a successful full run, the baseline for the next cycles is updated.
                        sentiment_analyzer.recalculate_baseline()
                    else:
                        print("WARNING: Full analysis cycle failed. Will retry next time.")
                else:
                    print(f"\n--- TIBURON-01: STARTING NEW LIGHT ANALYSIS CYCLE ({time.ctime()}) ---")
                    if last_full_data and last_market_context:
                        # Pass the same instance to the light cycle function
                        run_light_analysis_cycle(config_manager, last_full_data, last_market_context, sentiment_analyzer)
                    else:
                        print("WARNING: Cannot run light cycle, no data from a successful full cycle exists. Waiting for next full cycle.")

                cycle_counter += 1
                sleep_interval = config_manager.get_light_cycle_interval()
                print(f"--- CYCLE COMPLETE. SLEEPING FOR {sleep_interval} SECONDS ---")
                time.sleep(sleep_interval)

            else:
                # Original behavior: only full cycles
                print(f"\n--- TIBURON-01: STARTING NEW ANALYSIS CYCLE ({time.ctime()}) ---")
                run_analysis_cycle(config_manager, sentiment_analyzer)
                # Recalculate baseline after every full cycle in this mode too
                sentiment_analyzer.recalculate_baseline()
                sleep_interval = config_manager.get_full_cycle_interval()
                print(f"--- CYCLE COMPLETE. SLEEPING FOR {sleep_interval} SECONDS ---")
                time.sleep(sleep_interval)

        except Exception as e:
            print(f"FATAL ERROR occurred during analysis cycle: {e}")
            # Optional: add a longer sleep time on fatal error to prevent spamming
            time.sleep(60)

if __name__ == "__main__":
    main()
