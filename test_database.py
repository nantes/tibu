import os
import time
from datetime import datetime, timezone
from src.database.manager import initialize_database, save_timeseries_data, update_latest_price
from src.data_fetcher import get_all_metrics
from src.sentiment.news_analyzer import get_vader_sentiment_score, fetch_asset_news
from src.config.manager import ConfigManager

def test_database():
    """
    A standalone script to test the database functionality.
    """
    print("--- Starting Database Test ---")

    # 1. Initialize DB
    initialize_database()
    print("Database initialized.")

    # 2. Fetch some data
    config_manager = ConfigManager()
    target_slug = config_manager.get_target_slug()
    symbol = config_manager.get_symbol_mapping().get(target_slug)

    print(f"Fetching data for {target_slug}...")
    all_data = get_all_metrics(slug=target_slug)
    if not all_data:
        print("Failed to fetch data. Aborting test.")
        return

    # news = fetch_asset_news(target_slug)
    # vader_score = get_vader_sentiment_score(news)
    vader_score = 0.5 # Dummy value
    print("Data fetched.")

    # 3. Save timeseries data
    print("Saving timeseries data...")
    save_timeseries_data(symbol, all_data, vader_score)
    print("Timeseries data saved.")

    # 4. Update latest price (simulate light cycle)
    print("Simulating light cycle update...")
    current_timestamp = int(datetime.now(timezone.utc).timestamp())
    live_price = 12345.67
    update_latest_price(current_timestamp, symbol, live_price)
    print("Light cycle update saved.")

    print("--- Database Test Finished ---")
    print("To verify, check the contents of data/tiburon_lair.db")

if __name__ == "__main__":
    # Need to set PYTHONPATH for this to work
    # Example: PYTHONPATH=. python3 test_database.py
    from dotenv import load_dotenv
    load_dotenv()
    test_database()
