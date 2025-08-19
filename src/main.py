from data_ingestion import get_ohlc_data
from analysis import calculate_sma

def main():
    """
    Main function to demonstrate the data ingestion and analysis pipeline.
    """
    coin_id = 'bitcoin'
    vs_currency = 'usd'
    days = 90  # Fetch data for the last 90 days
    sma_window = 20

    print(f"Fetching historical data for {coin_id}...")
    try:
        data_df = get_ohlc_data(coin_id, vs_currency, days)
        print("Data fetched successfully.")

        print(f"Calculating {sma_window}-day SMA...")
        data_df = calculate_sma(data_df, sma_window)
        print("SMA calculated successfully.")

        print("\n--- TIBURON-01: ANALYSIS OUTPUT ---")
        print(f"Latest data for {coin_id} with {sma_window}-day SMA:")
        # Print the last 5 rows to show the result
        print(data_df.tail(5))
        print("\n--- END OF ANALYSIS ---")

    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
