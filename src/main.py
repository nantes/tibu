from data_ingestion import get_ohlc_data
from analysis import calculate_sma
from sentiment.news_fetcher import get_crypto_news
from sentiment.analyzer import analyze_sentiment
from derivatives.data_fetcher import get_derivatives_data
from derivatives.analyzer import analyze_derivatives_data
import pandas as pd

def run_technical_analysis():
    """Performs and prints the technical analysis part."""
    print("\n--- LAYER 2: TECHNICAL ANALYSIS (Price/Volume) ---")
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
        print(data_df.tail(3))
    except Exception as e:
        print(f"An error occurred during technical analysis: {e}")

def run_sentiment_analysis():
    """Performs and prints the sentiment analysis part."""
    print("\n--- LAYER 5: SENTIMENT ANALYSIS (News) ---")
    print("Fetching recent crypto news headlines...")
    headlines = get_crypto_news(query='bitcoin OR cryptocurrency', page_size=20)

    if not headlines:
        print("Could not fetch news headlines. Sentiment analysis skipped.")
        return

    sentiments = [analyze_sentiment(headline) for headline in headlines]
    average_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0

    print(f"\nOverall Market Sentiment Score (avg. of {len(sentiments)} headlines): {average_sentiment:.4f}")

def run_derivatives_analysis():
    """Performs and prints the derivatives analysis part."""
    print("\n--- LAYER 4: DERIVATIVES ANALYSIS (Leverage) ---")
    symbol = 'BTCUSDT'
    print(f"Fetching derivatives data for {symbol}...")

    data = get_derivatives_data(symbol=symbol, limit=100)

    if not data:
        print("Could not fetch derivatives data. Derivatives analysis skipped.")
        return

    metrics = analyze_derivatives_data(data)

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


def main():
    """
    Main function to demonstrate the multi-layer analysis pipeline.
    """
    print("--- TIBURON-01: ANALYSIS ENGINE START ---")

    # Run Layer 2 Analysis
    run_technical_analysis()

    # Run Layer 5 Analysis
    run_sentiment_analysis()

    # Run Layer 4 Analysis
    run_derivatives_analysis()

    print("\n--- END OF ANALYSIS ---")

if __name__ == "__main__":
    main()
