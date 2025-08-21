import os
import time
from dotenv import load_dotenv
from newsapi import NewsApiClient

# Local module imports
from src.config.manager import ConfigManager
from src.data_ingestion import get_ohlc_data
from src.analysis import AnalysisEngine
from src.sentiment.news_fetcher import get_crypto_news
from src.sentiment.twitter_fetcher import get_recent_tweets
from src.sentiment.analyzer import get_blended_sentiment_score, get_sentiment_signal
from src.derivatives.data_fetcher import get_derivatives_data
from src.derivatives.analyzer import analyze_derivatives_data, get_derivatives_signal
from src.narrative.analyzer import analyze_narratives, get_narrative_signal
from src.microstructure.data_fetcher import get_order_book_data
from src.microstructure.analyzer import analyze_order_book, get_microstructure_signal
from src.broker.mexc_client import place_order
from src.broker.position_manager import check_and_update_trades
from src.learning.optimizer import adjust_weights
from src.trade_recorder.recorder import record_trade
from src.trade_recorder.performance_analyzer import analyze_performance
from src.onchain.data_fetcher import get_exchange_netflow_data
from src.onchain.analyzer import analyze_netflow_data, get_onchain_signal

def run_analysis_cycle(config_manager: ConfigManager, news_client: NewsApiClient):
    """
    Runs a single, complete analysis and trading cycle.
    """
    target_pair = config_manager.get_target_pair()
    print(f"--- Analyzing Pair: {target_pair} ---")

    # --- Data Ingestion ---
    price_df = get_ohlc_data(pair=target_pair, interval=1440)
    if price_df.empty:
        print("CRITICAL ERROR: Could not fetch OHLC data. Skipping cycle.")
        return

    # TODO: Create a more robust mapping system for pairs/symbols
    bybit_symbol = "BTCUSDT" if target_pair == "XBTUSD" else "ETHUSDT"
    derivatives_data = get_derivatives_data(kraken_pair=target_pair, bybit_symbol=bybit_symbol)
    microstructure_data = get_order_book_data(pair=target_pair)
    news_data = get_crypto_news(query='cryptocurrency', client=news_client)
    tweets = get_recent_tweets(query=f"${bybit_symbol.replace('USDT', '')}") # e.g., $BTC
    onchain_netflow_data = get_exchange_netflow_data()

    # --- Analysis & Signal Generation (The 5 Senses) ---
    engine = AnalysisEngine(weights=config_manager.get_weights())
    signals = {}

    # Technical Analysis
    signals['technical'] = engine.get_technical_signal(price_df)

    # Derivatives Analysis
    derivatives_metrics = analyze_derivatives_data(derivatives_data)
    signals['derivatives'] = get_derivatives_signal(derivatives_metrics)

    # Microstructure Analysis
    microstructure_metrics = analyze_order_book(microstructure_data)
    current_price = derivatives_data.get('last_trade_price')
    signals['microstructure'] = get_microstructure_signal(microstructure_metrics, current_price)

    # Sentiment Analysis
    news_headlines = news_data.get('articles', [])
    blended_score = get_blended_sentiment_score(news_headlines, tweets)
    signals['sentiment'] = get_sentiment_signal(blended_score)

    # Narrative Analysis
    # Define a default list of narratives to check
    narratives_to_check = ['AI', 'RWA', 'DePIN', 'Gaming', 'Memecoin']
    narrative_metrics = analyze_narratives(narratives_to_check, client=news_client)
    signals['narrative'] = get_narrative_signal(narrative_metrics)

    # On-chain Analysis
    onchain_metrics = analyze_netflow_data(onchain_netflow_data)
    signals['onchain'] = get_onchain_signal(onchain_metrics)

    # --- Decision & Execution ---
    final_decision = engine.analyze(signals)
    print(f"--- TIBURON-01 FINAL DECISION: {final_decision} ---")

    if final_decision in ['LONG', 'SHORT']:
        entry_price = derivatives_data.get('last_trade_price')
        if entry_price:
            quantity = 0.001  # Example quantity
            side = 'BUY' if final_decision == 'LONG' else 'SELL'
            if not config_manager.is_paper_trading_mode():
                place_order(symbol=f"{target_pair.replace('USD', '')}USDT", side=side, order_type='MARKET', quantity=quantity)
            else:
                print(f"PAPER TRADING MODE: Would place {side} order for {quantity} of {target_pair}.")
            record_trade(final_decision, 'PENDING', entry_price, quantity, list(signals.values()))
        else:
            print("Could not determine entry price, skipping trade recording.")

    # --- Position Management & Learning ---
    price_for_pos_mgmt = derivatives_data.get('last_trade_price')
    if price_for_pos_mgmt:
        check_and_update_trades(price_for_pos_mgmt, config_manager)

    analyze_performance()
    adjust_weights(config_manager)

def main():
    """
    The main execution loop for the trading bot.
    """
    load_dotenv()
    config_manager = ConfigManager()

    # Instantiate clients once
    news_api_key = os.getenv('NEWS_API_KEY')
    if not news_api_key:
        print("Warning: NEWS_API_KEY not found. Sentiment and Narrative analysis will be disabled.")
        news_client = None
    else:
        news_client = NewsApiClient(api_key=news_api_key)

    while True:
        cycle_interval = config_manager.get_cycle_interval()
        print(f"\n--- TIBURON-01: STARTING NEW ANALYSIS CYCLE ({time.ctime()}) ---")

        try:
            run_analysis_cycle(config_manager, news_client)
        except Exception as e:
            print(f"FATAL ERROR occurred during analysis cycle: {e}")
            # Optionally add more robust error handling here, like sending a notification

        print(f"--- CYCLE COMPLETE. SLEEPING FOR {cycle_interval} SECONDS ---")
        time.sleep(cycle_interval)

if __name__ == "__main__":
    main()
