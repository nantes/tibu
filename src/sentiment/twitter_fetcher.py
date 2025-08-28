import os
import logging
import tweepy
from dotenv import load_dotenv

# import snscrape.modules.twitter as sntwitter

load_dotenv()
logger = logging.getLogger(__name__)

# --- Primary implementation using Tweepy (requires developer API keys) ---
def fetch_tweets(cashtag: str, limit: int = 100) -> list[str]:
    """
    Fetches recent tweets for a given cashtag using the Tweepy library.
    Requires Twitter Developer API v2 credentials.
    """
    logger.debug(f"Executing {__name__}.fetch_tweets for cashtag: {cashtag}...")
    bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
    if not bearer_token:
        logger.error("TWITTER_BEARER_TOKEN environment variable not set. Cannot fetch tweets.")
        return []

    try:
        client = tweepy.Client(bearer_token)
        query = f"{cashtag} lang:en -is:retweet"
        # Note: max_results for recent search is 10-100. Default is 10.
        # We'll clamp the limit to be within this range.
        safe_limit = max(10, min(100, limit))

        response = client.search_recent_tweets(query=query, max_results=safe_limit, tweet_fields=["text"])

        if response.data:
            tweets = [tweet.text for tweet in response.data]
            logger.info(f"Successfully fetched {len(tweets)} tweets for cashtag {cashtag} using Tweepy.")
            logger.debug(f"{__name__}.fetch_tweets completed successfully.")
            return tweets
        else:
            logger.info(f"No recent tweets found for {cashtag} using Tweepy.")
            return []

    except Exception as e:
        logger.error(f"Failed to fetch tweets using Tweepy for {cashtag}: {e}", exc_info=True)
        return []


# --- Alternative implementation using snscrape (currently has import issues) ---
#
# def fetch_tweets_snscrape(cashtag: str, limit: int = 100) -> list[str]:
#     """
#     Fetches recent tweets for a given cashtag (e.g., "$BTC").
#
#     Args:
#         cashtag: The cashtag to search for.
#         limit: The maximum number of tweets to return.
#
#     Returns:
#         A list of tweet texts. Returns an empty list on failure.
#     """
#     logger.debug(f"Executing {__name__}.fetch_tweets_snscrape for cashtag: {cashtag}...")
#     tweets = []
#     query = f"{cashtag} lang:en"
#
#     try:
#         for i, tweet in enumerate(sntwitter.TwitterSearchScraper(query).get_items()):
#             if i >= limit:
#                 break
#             tweets.append(tweet.rawContent)
#
#         logger.info(f"Successfully fetched {len(tweets)} tweets for cashtag {cashtag} using snscrape.")
#         logger.debug(f"{__name__}.fetch_tweets_snscrape completed successfully.")
#         return tweets
#     except Exception as e:
#         logger.error(f"Failed to fetch tweets using snscrape for {cashtag}: {e}", exc_info=True)
#         logger.warning("snscrape failed. Falling back to dummy data for this cycle.")
#         return []


if __name__ == '__main__':
    # Example usage:
    # Make sure to have a .env file with TWITTER_BEARER_TOKEN for this to work.
    target_cashtag = "$BTC"
    print(f"Fetching tweets for {target_cashtag} using Tweepy...")
    recent_tweets = fetch_tweets(target_cashtag, limit=10)

    if recent_tweets:
        print("\nRecent Tweets:")
        for i, text in enumerate(recent_tweets):
            print(f"{i+1}. {text[:100]}...") # Print first 100 chars
    else:
        print("No tweets found or failed to fetch. Is TWITTER_BEARER_TOKEN set in your .env file?")
