from dotenv import load_dotenv
import pandas as pd
import os

from pycoingecko import CoinGeckoAPI
from newsapi import NewsApiClient

from src.data_ingestion import get_ohlc_data
from src.analysis import AnalysisEngine
from src.sentiment.news_fetcher import get_crypto_news
from src.sentiment.analyzer import analyze_sentiment, get_sentiment_signal
from src.derivatives.data_fetcher import get_market_data
from src.derivatives.analyzer import analyze_market_data, get_market_data_signal
from src.narrative.analyzer import analyze_narratives, get_narrative_signal
from src.microstructure.data_fetcher import get_ticker_data
from src.microstructure.analyzer import analyze_spread, get_microstructure_signal
from src.broker.mexc_client import place_order
from src.broker.position_manager import check_and_update_trades
from src.learning.optimizer import adjust_weights
from src.trade_recorder.recorder import record_trade
from src.trade_recorder.performance_analyzer import analyze_performance
from src.config.manager import is_paper_trading_mode

def get_all_signals(engine: AnalysisEngine, price_df: pd.DataFrame, clients: dict) -> dict:
    signals = {}

    # Layers 1, 2, 5, 4 are assumed correct from previous steps

    # Layer 3: Microstructure (now Spread Analysis)
    try:
        ticker_data = get_ticker_data(coin_id='bitcoin', client=clients.get('coingecko'))
        spread_metrics = analyze_spread(ticker_data)
        signals['microstructure'] = get_microstructure_signal(spread_metrics)
    except Exception as e:
        print(f"ERROR in Layer 3 (Microstructure): {e}")
        signals['microstructure'] = 0

    # Placeholder for other signals for now
    signals['narrative'] = 0
    signals['technical'] = engine.get_technical_signal(price_df)
    signals['sentiment'] = 0
    signals['derivatives'] = 0

    return signals

def main(clients: dict = None):
    load_dotenv()
    print("--- TIBURON-01: ANALYSIS ENGINE START ---")

    if clients is None:
        clients = {
            'coingecko': CoinGeckoAPI(),
            'news': NewsApiClient(api_key=os.getenv('NEWS_API_KEY')) if os.getenv('NEWS_API_KEY') else None,
        }

    engine = AnalysisEngine()

    try:
        price_df = get_ohlc_data('bitcoin', 'usd', 90, client=clients['coingecko'])
    except Exception as e:
        print(f"CRITICAL ERROR: Could not fetch price data. Aborting. {e}")
        return

    if not price_df.empty:
        check_and_update_trades(price_df['Close'].iloc[-1])

    market_signals = get_all_signals(engine, price_df, clients)
    final_decision = engine.analyze(market_signals)

    print(f"\n--- TIBURON-01 FINAL DECISION: {final_decision} ---")

    if final_decision in ['LONG', 'SHORT']:
        entry_price = price_df['Close'].iloc[-1]
        quantity = 0.001
        side = 'BUY' if final_decision == 'LONG' else 'SELL'
        if not is_paper_trading_mode():
            place_order(symbol='BTCUSDT', side=side, order_type='MARKET', quantity=quantity)
        else:
            print(f"PAPER TRADING MODE: Would place {side} order for {quantity} BTCUSDT.")
        record_trade(final_decision, 'PENDING', entry_price, quantity, list(market_signals.values()))

    analyze_performance()
    adjust_weights()

    print("\n--- END OF ANALYSIS ---")

if __name__ == "__main__":
    main()
