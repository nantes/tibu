from src.data_ingestion import get_ohlc_data
from src.analysis import calculate_sma, get_technical_signal
from src.sentiment.news_fetcher import get_crypto_news
from src.sentiment.analyzer import analyze_sentiment, get_sentiment_signal
from src.derivatives.data_fetcher import get_derivatives_data
from src.derivatives.analyzer import analyze_derivatives_data, get_derivatives_signal
from src.narrative.analyzer import analyze_narratives, get_narrative_signal
from src.microstructure.data_fetcher import get_order_book_snapshot
from src.microstructure.analyzer import detect_walls, get_microstructure_signal
from src.execution.engine import make_decision, simulate_trade_outcome
from src.trade_recorder.recorder import record_trade
from src.trade_recorder.performance_analyzer import analyze_performance
import pandas as pd

# Each run_* function is responsible for one layer of analysis.
# It prints its findings and returns a single signal ('BUY', 'SELL', 'NEUTRAL').

def run_technical_analysis(price_df: pd.DataFrame):
    print("\n--- LAYER 2: TECHNICAL ANALYSIS (Price/Volume) ---")
    try:
        # ... (logic is unchanged)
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
    # ... (logic is unchanged)
    if not news_data or not news_data.get('articles'): return 'NEUTRAL'
    headlines = news_data['articles']
    average_sentiment = sum(analyze_sentiment(h) for h in headlines) / len(headlines) if headlines else 0
    signal = get_sentiment_signal(average_sentiment)
    print(f"Average Sentiment Score: {average_sentiment:.4f} (Contrarian) -> Signal: {signal}")
    return signal

def run_derivatives_analysis():
    print("\n--- LAYER 4: DERIVATIVES ANALYSIS (Leverage) ---")
    data = get_derivatives_data(symbol='BTCUSDT', limit=100)
    # ... (logic is unchanged)
    if not data: return 'NEUTRAL'
    metrics = analyze_derivatives_data(data)
    signal = get_derivatives_signal(metrics)
    print(f"Derivatives Metrics: {metrics} -> Signal: {signal}")
    return signal

def run_narrative_analysis():
    print("\n--- LAYER 1: NARRATIVE ANALYSIS (Market Focus) ---")
    narratives = ['AI', 'RWA', 'DePIN', 'Layer 2', 'GameFi']
    ranked_narratives = analyze_narratives(narratives)
    # ... (logic is unchanged)
    if not ranked_narratives: return 'NEUTRAL'
    signal = get_narrative_signal(ranked_narratives)
    print(f"Narrative Ranking: {ranked_narratives} -> Signal: {signal}")
    return signal

def run_microstructure_analysis(price_df: pd.DataFrame):
    print("\n--- LAYER 3: MICROSTRUCTURE ANALYSIS (Order Book) ---")
    if price_df.empty:
        print("Signal: NEUTRAL (no price data)")
        return 'NEUTRAL'

    order_book = get_order_book_snapshot(symbol='BTCUSDT')
    if not order_book:
        print("Signal: NEUTRAL (no order book data)")
        return 'NEUTRAL'

    current_price = price_df['Close'].iloc[-1]
    walls = detect_walls(order_book)
    signal = get_microstructure_signal(walls, current_price)
    print(f"Detected Walls: {walls} -> Signal: {signal}")
    return signal

def run_performance_report():
    print("\n" + "="*20 + " PERFORMANCE REPORT " + "="*20)
    # ... (logic is unchanged)
    report = analyze_performance()
    print(f"Total Trades Logged: {report.get('total_trades', 0)}")
    print(f"Overall Win Rate: {report.get('win_rate', 0)}%")
    print("\nWin Rate by Signal Layer:")
    for layer, stats in report.get('win_rate_by_layer', {}).items():
        print(f"  - {layer}: {stats['win_rate']}% ({stats['trades']} trades)")
    print("="*58)

def main():
    print("--- TIBURON-01: ANALYSIS ENGINE START ---")

    price_df = get_ohlc_data('bitcoin', 'usd', 90)

    signals = [
        run_narrative_analysis(),
        run_technical_analysis(price_df),
        run_sentiment_analysis(),
        run_derivatives_analysis(),
        run_microstructure_analysis(price_df) # Replaced placeholder
    ]

    final_decision = make_decision(signals)

    print("\n--- TIBURON-01 FINAL DECISION ---")
    print(f"Signal Vector: {signals}")
    print(f"DECISION: {final_decision}")

    if final_decision in ['EXECUTE_LONG', 'EXECUTE_SHORT']:
        outcome = simulate_trade_outcome(final_decision, price_df)
        print(f"SIMULATED OUTCOME: {outcome}")
        record_trade(final_decision, outcome, signals)
        print("Trade has been logged.")

    run_performance_report()

    print("\n--- END OF ANALYSIS ---")

if __name__ == "__main__":
    main()
