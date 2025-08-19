from src.data_ingestion import get_ohlc_data
from src.analysis import calculate_sma, get_technical_signal
from src.sentiment.news_fetcher import get_crypto_news
from src.sentiment.analyzer import analyze_sentiment, get_sentiment_signal
from src.derivatives.data_fetcher import get_derivatives_data
from src.derivatives.analyzer import analyze_derivatives_data, get_derivatives_signal
from src.narrative.analyzer import analyze_narratives, get_narrative_signal
from src.execution.engine import make_decision
import pandas as pd

def run_technical_analysis():
    """Performs technical analysis and returns a signal."""
    print("\n--- LAYER 2: TECHNICAL ANALYSIS (Price/Volume) ---")
    try:
        data_df = get_ohlc_data('bitcoin', 'usd', 90)
        if data_df.empty:
            print("Signal: NEUTRAL (no data)")
            return 'NEUTRAL'

        data_df = calculate_sma(data_df, 20)
        signal = get_technical_signal(data_df)
        print(f"Latest Close: {data_df['Close'].iloc[-1]:.2f}, SMA(20): {data_df['SMA_20'].iloc[-1]:.2f}")
        print(f"Signal: {signal}")
        return signal
    except Exception as e:
        print(f"An error occurred: {e}")
        print("Signal: NEUTRAL (error)")
        return 'NEUTRAL'

def run_sentiment_analysis():
    """Performs sentiment analysis and returns a contrarian signal."""
    print("\n--- LAYER 5: SENTIMENT ANALYSIS (News) ---")
    news_data = get_crypto_news(query='bitcoin OR cryptocurrency', page_size=100)
    if not news_data or not news_data.get('articles'):
        print("Signal: NEUTRAL (no data)")
        return 'NEUTRAL'

    headlines = news_data['articles']
    sentiments = [analyze_sentiment(headline) for headline in headlines]
    average_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0
    signal = get_sentiment_signal(average_sentiment)
    print(f"Average Sentiment Score: {average_sentiment:.4f} (Contrarian Strategy)")
    print(f"Signal: {signal}")
    return signal

def run_derivatives_analysis():
    """Performs derivatives analysis and returns a signal."""
    print("\n--- LAYER 4: DERIVATIVES ANALYSIS (Leverage) ---")
    data = get_derivatives_data(symbol='BTCUSDT', limit=100)
    if not data:
        print("Signal: NEUTRAL (no data)")
        return 'NEUTRAL'

    metrics = analyze_derivatives_data(data)
    signal = get_derivatives_signal(metrics)
    print(f"Derivatives Metrics: {metrics}")
    print(f"Signal: {signal}")
    return signal

def run_narrative_analysis():
    """Performs narrative analysis and returns a signal."""
    print("\n--- LAYER 1: NARRATIVE ANALYSIS (Market Focus) ---")
    narratives = ['AI', 'RWA', 'DePIN', 'Layer 2', 'GameFi']
    ranked_narratives = analyze_narratives(narratives)
    if not ranked_narratives:
        print("Signal: NEUTRAL (no data)")
        return 'NEUTRAL'

    signal = get_narrative_signal(ranked_narratives)
    print(f"Narrative Ranking: {ranked_narratives}")
    print(f"Signal: {signal}")
    return signal

def main():
    """
    Main function to demonstrate the multi-layer analysis and decision-making pipeline.
    """
    print("--- TIBURON-01: ANALYSIS ENGINE START ---")

    signals = []
    signals.append(run_narrative_analysis())
    signals.append(run_technical_analysis())
    signals.append(run_sentiment_analysis())
    signals.append(run_derivatives_analysis())

    # We don't have Layer 3, so we'll add a placeholder NEUTRAL signal.
    # The protocol requires a decision based on 5 layers.
    signals.append('NEUTRAL')
    print("\n--- SIGNAL SUMMARY ---")
    print(f"Layer 1 (Narrative): {signals[0]}")
    print(f"Layer 2 (Technical): {signals[1]}")
    print(f"Layer 5 (Sentiment): {signals[2]}")
    print(f"Layer 4 (Derivatives): {signals[3]}")
    print(f"Layer 3 (Microstructure): {signals[4]} (Not Implemented)")

    final_decision = make_decision(signals)

    print("\n" + "="*40)
    print("|| TIBURON-01 FINAL DECISION".center(38) + "||")
    print("||" + f"{final_decision}".center(38) + "||")
    print("="*40)

if __name__ == "__main__":
    main()
