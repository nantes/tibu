# Forcing a recompile to clear any stale .pyc files.
import os
import time
import pandas as pd
from dotenv import load_dotenv

# Local module imports
from src.config.manager import ConfigManager
from src.data_fetcher import get_all_metrics
from src.data.context import MarketDataContext
from src.analysis import AnalysisEngine
from src.derivatives.analyzer import analyze_derivatives_data
from src.sentiment.analyzer import analyze_sentiment_data
from src.sentiment.news_analyzer import fetch_asset_news, get_vader_sentiment_score
from src.signals.derivatives import get_derivatives_signal
from src.signals.sentiment import get_sentiment_signal
from src.signals.onchain import get_onchain_signal
from src.onchain.analyzer import analyze_onchain_data
from src.volatility.analyzer import get_normalized_atr, get_volatility_signal
from src.broker.mexc_client import place_order, place_sl_tp_order, get_usdt_balance
from src.risk.position_sizer import calculate_position_size
from src.broker.position_manager import check_and_update_trades
from src.learning.optimizer import adjust_weights
from src.trade_recorder.recorder import record_trade
from src.trade_recorder.performance_analyzer import analyze_performance

def run_analysis_cycle(config_manager: ConfigManager):
    """
    Runs a single, complete analysis and trading cycle using the unified Santiment data source.
    """
    target_slug = config_manager.get_target_slug() # Updated to get slug
    print(f"--- Analyzing Asset: {target_slug} ---")

    # 1. Fetch all data in a single call
    all_data = get_all_metrics(slug=target_slug)
    if not all_data:
        print("CRITICAL ERROR: Could not fetch data from Santiment. Skipping cycle.")
        return

    # 2. Analyze all layers
    engine = AnalysisEngine(weights=config_manager.get_weights())
    signals = {}

    # Technical Analysis & Context Creation
    price_df = pd.DataFrame(all_data.get('ohlcv', []))
    if price_df.empty:
        print("CRITICAL ERROR: Price data is empty. Skipping cycle.")
        return

    market_context = MarketDataContext(price_df)
    signals['technical'] = engine.get_technical_signal(market_context)

    # Derivatives Analysis
    derivatives_metrics = analyze_derivatives_data(all_data)
    signals['derivatives'] = get_derivatives_signal(derivatives_metrics)

    # Sentiment Analysis
    news = fetch_asset_news(target_slug)
    vader_score = get_vader_sentiment_score(news)
    sentiment_metrics = analyze_sentiment_data(all_data)
    signals['sentiment'] = get_sentiment_signal(sentiment_metrics, vader_score=vader_score)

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

            record_trade(final_decision, 'PENDING', entry_price, quantity, list(signals.values()))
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
                record_trade(final_decision, 'PENDING', entry_price, quantity, list(signals.values()))
            else:
                print("Skipping trade due to zero quantity.")
        else:
            print("Could not determine entry price, skipping trade execution.")

    # 5. Manage Positions & Learn
    current_price = price_df['close'].iloc[-1] if not price_df.empty else None
    if current_price:
        check_and_update_trades(current_price, config_manager)

    analyze_performance()
    adjust_weights(config_manager)

def main():
    """
    The main execution loop for the trading bot.
    """
    load_dotenv()
    config_manager = ConfigManager()

    while True:
        cycle_interval = config_manager.get_cycle_interval()
        print(f"\n--- TIBURON-01: STARTING NEW ANALYSIS CYCLE ({time.ctime()}) ---")

        try:
            run_analysis_cycle(config_manager)
        except Exception as e:
            print(f"FATAL ERROR occurred during analysis cycle: {e}")

        print(f"--- CYCLE COMPLETE. SLEEPING FOR {cycle_interval} SECONDS ---")
        time.sleep(cycle_interval)

if __name__ == "__main__":
    main()
