import os
import logging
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
