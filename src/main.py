from dotenv import load_dotenv
from src.data_ingestion import get_ohlc_data
from src.analysis import calculate_sma, get_technical_signal
from src.sentiment.news_fetcher import get_crypto_news
from src.sentiment.analyzer import analyze_sentiment, get_sentiment_signal
from src.derivatives.data_fetcher import get_derivatives_data
from src.derivatives.analyzer import analyze_derivatives_data, get_derivatives_signal
from src.narrative.analyzer import analyze_narratives, get_narrative_signal
from src.microstructure.data_fetcher import get_order_book_snapshot
from src.microstructure.analyzer import detect_walls, get_microstructure_signal
from src.execution.engine import make_decision
from src.trade_recorder.recorder import record_trade
from src.trade_recorder.performance_analyzer import analyze_performance
from src.broker.mexc_client import place_order
from src.broker import position_manager
from src.learning import optimizer
import pandas as pd

# (All run_*_analysis functions remain the same)
def run_technical_analysis(price_df: pd.DataFrame):
    print("\n--- LAYER 2: TECHNICAL ANALYSIS (Price/Volume) ---")
    try:
        if price_df.empty: return 'NEUTRAL'
        price_df = calculate_sma(price_df.copy(), 20)
        signal = get_technical_signal(price_df)
        print(f"Latest Close: {price_df['Close'].iloc[-1]:.2f}, SMA(20): {price_df['SMA_20'].iloc[-1]:.2f} -> Signal: {signal}")
        return signal
    except Exception as e:
        print(f"An error occurred: {e}")
        return 'NEUTRAL'

def run_sentiment_analysis():
    print("\n--- LAYER 5: SENTIMENT ANALYSIS (News) ---")
    news_data = get_crypto_news(query='bitcoin OR cryptocurrency', page_size=100)
    if not news_data or not news_data.get('articles'): return 'NEUTRAL'
    headlines = news_data['articles']
    average_sentiment = sum(analyze_sentiment(h) for h in headlines) / len(headlines) if headlines else 0
    signal = get_sentiment_signal(average_sentiment)
    print(f"Average Sentiment Score: {average_sentiment:.4f} (Contrarian) -> Signal: {signal}")
    return signal

def run_derivatives_analysis():
    print("\n--- LAYER 4: DERIVATIVES ANALYSIS (Leverage) ---")
    data = get_derivatives_data(symbol='BTCUSDT', limit=100)
    if not data: return 'NEUTRAL'
    metrics = analyze_derivatives_data(data)
    signal = get_derivatives_signal(metrics)
    print(f"Derivatives Metrics: {metrics} -> Signal: {signal}")
    return signal

def run_narrative_analysis():
    print("\n--- LAYER 1: NARRATIVE ANALYSIS (Market Focus) ---")
    narratives = ['AI', 'RWA', 'DePIN', 'Layer 2', 'GameFi']
    ranked_narratives = analyze_narratives(narratives)
    if not ranked_narratives: return 'NEUTRAL'
    signal = get_narrative_signal(ranked_narratives)
    print(f"Narrative Ranking: {ranked_narratives} -> Signal: {signal}")
    return signal

def run_microstructure_analysis(price_df: pd.DataFrame):
    print("\n--- LAYER 3: MICROSTRUCTURE ANALYSIS (Order Book) ---")
    if price_df.empty: return 'NEUTRAL'
    order_book = get_order_book_snapshot(symbol='BTCUSDT')
    if not order_book: return 'NEUTRAL'
    current_price = price_df['Close'].iloc[-1]
    walls = detect_walls(order_book)
    signal = get_microstructure_signal(walls, current_price)
    print(f"Detected Walls: {walls} -> Signal: {signal}")
    return signal

def run_performance_report():
    print("\n" + "="*20 + " PERFORMANCE REPORT " + "="*20)
    report = analyze_performance()
    print(f"Total Trades Logged: {report.get('total_trades', 0)}")
    print(f"Overall Win Rate: {report.get('win_rate', 0)}%")
    print("\nWin Rate by Signal Layer:")
    for layer, stats in report.get('win_rate_by_layer', {}).items():
        print(f"  - {layer}: {stats['win_rate']}% ({stats['trades']} trades)")
    print("="*58)

def main():
    load_dotenv()
    print("--- TIBURON-01: ANALYSIS ENGINE START ---")

    price_df = get_ohlc_data('bitcoin', 'usd', 90)

    # Before analyzing for new trades, check and update status of pending trades
    if not price_df.empty:
        current_price = price_df['Close'].iloc[-1]
        position_manager.check_and_update_trades(current_price)

    signals = [
        run_narrative_analysis(),
        run_technical_analysis(price_df),
        run_sentiment_analysis(),
        run_derivatives_analysis(),
        run_microstructure_analysis(price_df)
    ]

    final_decision = make_decision(signals)

    print("\n--- TIBURON-01 FINAL DECISION ---")
    print(f"Signal Vector: {signals}")
    print(f"DECISION: {final_decision}")

    if final_decision in ['EXECUTE_LONG', 'EXECUTE_SHORT']:
        entry_price = price_df['Close'].iloc[-1] if not price_df.empty else 0
        side = 'BUY' if final_decision == 'EXECUTE_LONG' else 'SELL'
        quantity = 0.001 # Define a fixed quantity for now

        # Execute a real order
        place_order(symbol='BTCUSDT', side=side, order_type='MARKET', quantity=quantity)

        # Log the executed trade as PENDING with entry price and quantity
        record_trade(final_decision, 'PENDING', entry_price, quantity, signals)

    run_performance_report()

    # Final step: learn from performance and adjust weights for the next run
    optimizer.adjust_weights()

    print("\n--- END OF ANALYSIS ---")

if __name__ == "__main__":
    main()
