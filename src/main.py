from data_ingestion import get_ohlc_data
from analysis import calculate_sma
from sentiment.news_fetcher import get_crypto_news
from sentiment.analyzer import analyze_sentiment
import pandas as pd

def run_technical_analysis():
    """Performs and prints the technical analysis part."""
    print("\n--- LAYER 2: TECHNICAL ANALYSIS ---")
    coin_id = 'bitcoin'
    vs_currency = 'usd'
    days = 90
    sma_window = 20

    print(f"Fetching historical price data for {coin_id}...")
    try:
        data_df = get_ohlc_data(coin_id, vs_currency, days)
        if data_df.empty:
            print("No price data returned.")
            return

        print("Calculating 20-day SMA...")
        data_df = calculate_sma(data_df, sma_window)

        print(f"\nLatest price data for {coin_id} with {sma_window}-day SMA:")
        print(data_df.tail(5))
    except Exception as e:
        print(f"An error occurred during technical analysis: {e}")

def run_sentiment_analysis():
    """Performs and prints the sentiment analysis part."""
    print("\n--- LAYER 5: SENTIMENT ANALYSIS ---")
    print("Fetching recent crypto news headlines...")
    headlines = get_crypto_news(query='bitcoin OR cryptocurrency', page_size=20)

    if not headlines:
        print("Could not fetch news headlines. Sentiment analysis skipped.")
        return

    sentiments = []
    analyzed_headlines = []
    for headline in headlines:
        score = analyze_sentiment(headline)
        sentiments.append(score)
        analyzed_headlines.append({'headline': headline, 'score': score})

    # Calculate average sentiment
    if sentiments:
        average_sentiment = sum(sentiments) / len(sentiments)
    else:
        average_sentiment = 0

    print("\nAnalyzed Headlines:")
    # Sort by score to see most positive/negative first
    analyzed_headlines.sort(key=lambda x: x['score'], reverse=True)
    for item in analyzed_headlines:
        print(f"  - Score: {item['score']:.4f}, Headline: {item['headline']}")

    print(f"\nOverall Market Sentiment Score (avg. of {len(sentiments)} headlines): {average_sentiment:.4f}")

def main():
    """
    Main function to demonstrate the multi-layer analysis pipeline.
    """
    print("--- TIBURON-01: ANALYSIS ENGINE START ---")

    # Run Layer 2 Analysis
    run_technical_analysis()

    # Run Layer 5 Analysis
    run_sentiment_analysis()

    print("\n--- END OF ANALYSIS ---")

if __name__ == "__main__":
    main()
