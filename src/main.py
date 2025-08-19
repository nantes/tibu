from src.data_ingestion import get_ohlc_data
from src.analysis import calculate_sma
from src.sentiment.news_fetcher import get_crypto_news
from src.sentiment.analyzer import analyze_sentiment
from src.derivatives.data_fetcher import get_derivatives_data
from src.derivatives.analyzer import analyze_derivatives_data
from src.narrative.analyzer import analyze_narratives
import pandas as pd

def run_technical_analysis():
    """Performs and prints the technical analysis part."""
    print("\n--- LAYER 2: TECHNICAL ANALYSIS (Price/Volume) ---")
    coin_id = 'bitcoin'
    # ... (rest of the function is unchanged)
    print(f"Fetching historical price data for {coin_id}...")
    try:
        data_df = get_ohlc_data(coin_id, 'usd', 90)
        if data_df.empty:
            print("No price data returned.")
            return
        data_df = calculate_sma(data_df, 20)
        print(f"\nLatest price data for {coin_id}:")
        print(data_df.tail(3))
    except Exception as e:
        print(f"An error occurred during technical analysis: {e}")

def run_sentiment_analysis():
    """Performs and prints the sentiment analysis part."""
    print("\n--- LAYER 5: SENTIMENT ANALYSIS (News) ---")
    news_data = get_crypto_news(query='bitcoin OR cryptocurrency', page_size=20)
    if not news_data or not news_data.get('articles'):
        print("Could not fetch news headlines. Sentiment analysis skipped.")
        return
    headlines = news_data['articles']
    sentiments = [analyze_sentiment(headline) for headline in headlines]
    average_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0
    print(f"Overall Market Sentiment Score (avg. of {len(sentiments)} headlines): {average_sentiment:.4f}")

def run_derivatives_analysis():
    """Performs and prints the derivatives analysis part."""
    print("\n--- LAYER 4: DERIVATIVES ANALYSIS (Leverage) ---")
    symbol = 'BTCUSDT'
    data = get_derivatives_data(symbol=symbol, limit=100)
    if not data:
        print("Could not fetch derivatives data. Derivatives analysis skipped.")
        return
    metrics = analyze_derivatives_data(data)
    # ... (rest of the function is unchanged)
    print("\nLatest Derivatives Info:")
    if 'funding_rate' in data and not data['funding_rate'].empty:
        latest_fr = data['funding_rate'].iloc[-1]['fundingRate']
        print(f"  - Latest Funding Rate: {latest_fr:.4f}")
    if 'open_interest' in data and not data['open_interest'].empty:
        latest_oi = data['open_interest'].iloc[-1]['sumOpenInterestValue']
        print(f"  - Latest Open Interest: ${latest_oi:,.0f}")
    print("\nCalculated Metrics:")
    if 'avg_funding_rate' in metrics:
        print(f"  - Average Funding Rate (100 periods): {metrics['avg_funding_rate']:.4f}")
    if 'oi_percent_change' in metrics:
        print(f"  - Open Interest Change (100 periods): {metrics['oi_percent_change']:.2f}%")

def run_narrative_analysis():
    """Performs and prints the narrative analysis part."""
    print("\n--- LAYER 1: NARRATIVE ANALYSIS (Market Focus) ---")
    narratives_to_track = ['AI', 'RWA', 'DePIN', 'Layer 2', 'Metaverse']

    ranked_narratives = analyze_narratives(narratives_to_track)

    if not ranked_narratives:
        print("Could not analyze narratives.")
        return

    print("\nDominant Narrative Ranking (by news volume):")
    for i, (narrative, count) in enumerate(ranked_narratives.items()):
        print(f"  {i+1}. {narrative}: {count} articles")

def main():
    """
    Main function to demonstrate the multi-layer analysis pipeline.
    """
    print("--- TIBURON-01: ANALYSIS ENGINE START ---")
    run_narrative_analysis()
    run_technical_analysis()
    run_sentiment_analysis()
    run_derivatives_analysis()
    print("\n--- END OF ANALYSIS ---")

if __name__ == "__main__":
    main()
