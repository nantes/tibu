import os
import tweepy

def get_recent_tweets(query: str, count: int = 20) -> list[str]:
    """
    Fetches the text of recent tweets matching a query.

    :param query: The search query (e.g., '$BTC').
    :param count: The number of tweets to fetch (max 100).
    :return: A list of tweet text strings.
    """
    bearer_token = os.getenv('TWITTER_BEARER_TOKEN')
    if not bearer_token:
        print("Warning: TWITTER_BEARER_TOKEN not found. Cannot fetch tweets.")
        return []

    try:
        # Initialize Tweepy Client with the bearer token
        client = tweepy.Client(bearer_token)

        # Search for recent tweets
        # https://docs.tweepy.org/en/stable/client.html#tweepy.Client.search_recent_tweets
        response = client.search_recent_tweets(
            query=query,
            max_results=max(10, min(100, count)), # API has a min of 10 and max of 100
            tweet_fields=["text"] # We only need the text of the tweet
        )

        if response.data:
            return [tweet.text for tweet in response.data]
        else:
            return []

    except Exception as e:
        print(f"An error occurred while fetching tweets: {e}")
        return []
