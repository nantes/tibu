import os
import logging
<<<<<<< HEAD
import tweepy
from typing import List

# Configure logging
logger = logging.getLogger(__name__)

def fetch_tweets_for_asset(cashtag: str, max_results: int = 100) -> List[str]:
    """
    Fetches recent tweets for a given asset's cashtag (e.g., "$BTC").

    Args:
        cashtag (str): The cashtag of the asset to search for.
        max_results (int): The maximum number of tweets to return (between 10 and 100).

    Returns:
        List[str]: A list of tweet texts. Returns an empty list if an error occurs
                   or no tweets are found.
    """
    logger.debug(f"Executing fetch_tweets_for_asset for cashtag: {cashtag}")
    bearer_token = os.getenv('TWITTER_BEARER_TOKEN')

    if not bearer_token:
        logger.warning("TWITTER_BEARER_TOKEN is not set. Cannot fetch tweets.")
        return []

    try:
        # Initialize Tweepy Client with the bearer token
        client = tweepy.Client(bearer_token)

        # Construct the query: search for the cashtag, exclude retweets, and filter for English
        query = f"{cashtag} -is:retweet lang:en"
        logger.debug(f"Constructed Twitter search query: {query}")

        # Fetch recent tweets
        response = client.search_recent_tweets(query=query, max_results=max_results)

        # The response object's `data` attribute contains the list of Tweet objects
        tweets = response.data
        if not tweets:
            logger.info(f"No recent tweets found for query: {query}")
            return []

        # Extract the text from each tweet
        tweet_texts = [tweet.text for tweet in tweets]
        logger.info(f"Successfully fetched {len(tweet_texts)} tweets for {cashtag}.")
        logger.debug(f"First tweet example: {tweet_texts[0]}" if tweet_texts else "No tweets to show.")

        return tweet_texts

    except tweepy.errors.TweepyException as e:
        logger.error(f"An error occurred while fetching tweets from Twitter API: {e}", exc_info=True)
        return []
    except Exception as e:
        logger.error(f"An unexpected error occurred in fetch_tweets_for_asset: {e}", exc_info=True)
        return []

if __name__ == '__main__':
    # Example usage for testing.
    # To run this, you must have a .env file with a valid TWITTER_BEARER_TOKEN.
    from dotenv import load_dotenv
    load_dotenv()

    logging.basicConfig(level=logging.INFO)

    btc_tweets = fetch_tweets_for_asset("$BTC")
    if btc_tweets:
        print(f"\n--- Found {len(btc_tweets)} tweets for $BTC ---")
        for i, tweet in enumerate(btc_tweets[:5]):
            print(f"{i+1}. {tweet[:100]}...")
    else:
        print("\nCould not fetch tweets for $BTC. Check token and API access.")

    eth_tweets = fetch_tweets_for_asset("$ETH")
    if eth_tweets:
        print(f"\n--- Found {len(eth_tweets)} tweets for $ETH ---")
        for i, tweet in enumerate(eth_tweets[:5]):
            print(f"{i+1}. {tweet[:100]}...")
    else:
        print("\nCould not fetch tweets for $ETH. Check token and API access.")
=======
import time
import tweepy
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

CACHE_DURATION_SECONDS = 600  # 10 minutes

class TwitterFetcher:
    """
    Fetches tweets for a given cashtag using the Twitter API, with a built-in cache
    to avoid hitting rate limits.
    """
    def __init__(self):
        logger.debug(f"Executing {self.__class__.__name__}.__init__...")
        self.cache = None
        self.last_fetch_time = 0
        self.bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
        self.client = None
        if self.bearer_token:
            try:
                self.client = tweepy.Client(self.bearer_token)
                logger.debug("Tweepy client initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to initialize Tweepy client: {e}", exc_info=True)
        else:
            logger.warning("TWITTER_BEARER_TOKEN not set. TwitterFetcher will not be able to fetch tweets.")
        logger.debug(f"{self.__class__.__name__}.__init__ completed.")


    def fetch_tweets(self, cashtag: str, limit: int = 100) -> list[str]:
        """
        Fetches recent tweets for a given cashtag (e.g., "$BTC"). It uses a
        cache to avoid making requests too frequently.

        Args:
            cashtag: The cashtag to search for.
            limit: The maximum number of tweets to return.

        Returns:
            A list of tweet texts. Returns an empty list or cached result on failure.
        """
        logger.debug(f"Executing {self.__class__.__name__}.fetch_tweets for cashtag: {cashtag}...")
        now = time.time()

        # Check if a fresh cache exists
        if self.cache is not None and (now - self.last_fetch_time) < CACHE_DURATION_SECONDS:
            logger.info(f"Returning cached Twitter data for {cashtag}.")
            logger.debug(f"{self.__class__.__name__}.fetch_tweets completed (from cache).")
            return self.cache

        logger.info(f"Cache for {cashtag} is stale or empty. Fetching fresh data from Twitter API...")

        if not self.client:
            logger.error("Tweepy client not initialized. Cannot fetch tweets.")
            return self.cache if self.cache is not None else []

        try:
            query = f"{cashtag} lang:en -is:retweet"
            safe_limit = max(10, min(100, limit))

            response = self.client.search_recent_tweets(query=query, max_results=safe_limit, tweet_fields=["text"])

            if response.data:
                tweets = [tweet.text for tweet in response.data]
                logger.info(f"Successfully fetched {len(tweets)} tweets for {cashtag}. Updating cache.")
                # Update cache on successful fetch
                self.cache = tweets
                self.last_fetch_time = now
                logger.debug(f"{self.__class__.__name__}.fetch_tweets completed successfully (new data).")
                return self.cache
            else:
                logger.info(f"No recent tweets found for {cashtag}. Returning empty list, but not updating cache time.")
                return []

        except tweepy.errors.TooManyRequests:
            logger.warning(f"Twitter API rate limit exceeded (429 Too Many Requests) for {cashtag}.")
            if self.cache is not None:
                logger.warning("Returning stale cache data due to rate limit.")
                return self.cache
            else:
                logger.warning("No cache available to return during rate limit.")
                return []
        except Exception as e:
            logger.error(f"Failed to fetch tweets using Tweepy for {cashtag}: {e}", exc_info=True)
            # Return stale cache on other errors as well, if it exists
            if self.cache is not None:
                logger.warning("Returning stale cache data due to an unexpected API error.")
                return self.cache
            else:
                logger.warning("No cache available to return after API error.")
                return []


if __name__ == '__main__':
    # Example usage:
    # Make sure to have a .env file with TWITTER_BEARER_TOKEN for this to work.
    fetcher = TwitterFetcher()
    target_cashtag = "$BTC"

    print("--- First Call (should fetch from API) ---")
    recent_tweets = fetcher.fetch_tweets(target_cashtag, limit=10)
    if recent_tweets:
        print(f"Found {len(recent_tweets)} tweets.")
    else:
        print("No tweets found or failed to fetch.")

    print("\n--- Second Call (should return from cache) ---")
    recent_tweets_cached = fetcher.fetch_tweets(target_cashtag, limit=10)
    if recent_tweets_cached:
        print(f"Found {len(recent_tweets_cached)} tweets from cache.")
    else:
        print("No tweets found in cache.")

    print(f"\nWaiting for cache to expire ({CACHE_DURATION_SECONDS} seconds)...")
    # time.sleep(CACHE_DURATION_SECONDS + 1)

    # print("\n--- Third Call (should fetch from API again) ---")
    # recent_tweets_new = fetcher.fetch_tweets(target_cashtag, limit=10)
    # if recent_tweets_new:
    #     print(f"Found {len(recent_tweets_new)} new tweets.")
    # else:
    #     print("No new tweets found or failed to fetch.")
>>>>>>> master
