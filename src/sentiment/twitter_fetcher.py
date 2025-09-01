import os
import logging
import time
import tweepy
from typing import List, Dict, Optional

# Configure logging
logger = logging.getLogger(__name__)

class TwitterFetcher:
    """
    A class to fetch tweets for a given asset's cashtag, with caching.
    """
    def __init__(self, cache_duration_seconds: int = 1800):
        """
        Initializes the TwitterFetcher.

        Args:
            cache_duration_seconds (int): The duration in seconds to cache results.
                                          Defaults to 1800 (30 minutes).
        """
        self.bearer_token: Optional[str] = os.getenv('TWITTER_BEARER_TOKEN')
        self.client: Optional[tweepy.Client] = None

        if not self.bearer_token:
            logger.warning("TWITTER_BEARER_TOKEN is not set. Cannot fetch new tweets.")
        else:
            self.client = tweepy.Client(self.bearer_token)

        self.cache: Dict[str, List[str]] = {}
        self.last_fetch_time: Dict[str, float] = {}
        self.cache_duration: int = cache_duration_seconds
        logger.debug("TwitterFetcher initialized.")

    def fetch_tweets_for_asset(self, asset_slug: str, max_results: int = 100) -> List[str]:
        """
        Fetches recent tweets for a given asset's slug (e.g., "bitcoin").
        Uses a cache to avoid frequent API calls.

        Args:
            asset_slug (str): The slug of the asset to search for (e.g., "bitcoin").
            max_results (int): The maximum number of tweets to return (between 10 and 100).

        Returns:
            List[str]: A list of tweet texts. Returns cached data if available and fresh,
                       or if a new API call fails. Returns an empty list if no data can be retrieved.
        """
        logger.debug(f"Request to fetch tweets for asset_slug: {asset_slug}")

        current_time = time.time()
        last_fetch = self.last_fetch_time.get(asset_slug)
        cached_tweets = self.cache.get(asset_slug)

        if last_fetch and (current_time - last_fetch) < self.cache_duration:
            age = int(current_time - last_fetch)
            logger.info(f"Using cached tweets for {asset_slug}. Cache is {age} seconds old (limit: {self.cache_duration}s).")
            return cached_tweets if cached_tweets is not None else []

        if not self.client:
            logger.warning("Twitter client not initialized. Cannot fetch new tweets.")
            if cached_tweets:
                logger.warning(f"Returning stale cache for {asset_slug} as client is unavailable.")
                return cached_tweets
            return []

        retries = 4
        backoff_in_seconds = 60

        for i in range(retries):
            try:
                logger.info(f"Cache for {asset_slug} is stale or empty. Fetching new tweets from Twitter API (Attempt {i+1}/{retries}).")
                query = f'"{asset_slug}" crypto lang:en -is:retweet'
                logger.debug(f"Constructed Twitter search query: {query}")

                response = self.client.search_recent_tweets(query=query, max_results=max_results)
                tweets = response.data

                if not tweets:
                    logger.info(f"No recent tweets found for query: {query}")
                    self.last_fetch_time[asset_slug] = time.time()
                    self.cache[asset_slug] = []
                    return []

                tweet_texts = [tweet.text for tweet in tweets]
                logger.info(f"Successfully fetched {len(tweet_texts)} new tweets for {asset_slug}.")

                self.cache[asset_slug] = tweet_texts
                self.last_fetch_time[asset_slug] = time.time()
                return tweet_texts

            except tweepy.errors.TooManyRequests:
                wait_time = backoff_in_seconds * (2 ** i)
                logger.warning(f"Twitter API rate limit exceeded for {asset_slug}. Waiting for {wait_time} seconds before retrying.")
                time.sleep(wait_time)
                continue

            except tweepy.errors.TweepyException as e:
                logger.error(f"A non-rate-limit Tweepy error occurred while fetching tweets for {asset_slug}: {e}", exc_info=True)
                break # Break on other Tweepy errors

            except Exception as e:
                logger.error(f"An unexpected error occurred in fetch_tweets_for_asset for {asset_slug}: {e}", exc_info=True)
                break # Break on unexpected errors

        logger.error(f"Failed to fetch tweets for {asset_slug} after {retries} attempts.")
        if cached_tweets:
            logger.warning(f"Returning stale cache for {asset_slug} after all fetch attempts failed.")
            return cached_tweets
        return []

if __name__ == '__main__':
    # Example usage for testing.
    # To run this, you must have a .env file with a valid TWITTER_BEARER_TOKEN.
    from dotenv import load_dotenv
    load_dotenv()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    fetcher = TwitterFetcher(cache_duration_seconds=15)

    print("\n--- First fetch for $BTC ---")
    btc_tweets = fetcher.fetch_tweets_for_asset("$BTC")
    if btc_tweets:
        print(f"Found {len(btc_tweets)} tweets.")
    else:
        print("Could not fetch tweets for $BTC.")

    print("\n--- Second fetch for $BTC (should be cached) ---")
    time.sleep(5)
    btc_tweets_cached = fetcher.fetch_tweets_for_asset("$BTC")
    if btc_tweets_cached:
        print(f"Found {len(btc_tweets_cached)} tweets from cache.")

    print("\n--- Waiting for cache to expire (15s) ---")
    time.sleep(11)

    print("\n--- Third fetch for $BTC (should be a new API call) ---")
    btc_tweets_new = fetcher.fetch_tweets_for_asset("$BTC")
    if btc_tweets_new:
        print(f"Found {len(btc_tweets_new)} new tweets.")
    else:
        print("Could not fetch new tweets for $BTC.")
