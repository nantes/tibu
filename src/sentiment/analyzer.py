import numpy as np
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# Define a custom lexicon with scores for financial/crypto terms
CRYPTO_LEXICON = {
    'rally': 3.0, 'soaring': 3.0, 'highs': 2.0, 'moon': 3.5, 'bullish': 3.0,
    'bearish': -3.0, 'crashing': -3.0, 'disaster': -3.0, 'plummeting': -3.0, 'dumping': -2.5,
}

# Create a single, reusable analyzer instance
_analyzer = SentimentIntensityAnalyzer()
_analyzer.lexicon.update(CRYPTO_LEXICON)

def _get_text_sentiment(text: str) -> float:
    """Helper function to analyze a single piece of text."""
    if not isinstance(text, str): return 0.0
    return _analyzer.polarity_scores(text)['compound']

def get_blended_sentiment_score(
    news_headlines: list[str],
    tweets: list[str],
    news_weight: float = 0.3,
    twitter_weight: float = 0.7
) -> float:
    """
    Calculates a blended sentiment score from news and Twitter,
    giving more weight to the faster, more emotional Twitter data.

    :param news_headlines: A list of news headline strings.
    :param tweets: A list of tweet text strings.
    :param news_weight: The weight to give to the news sentiment.
    :param twitter_weight: The weight to give to the Twitter sentiment.
    :return: A single, blended compound sentiment score.
    """
    # Calculate average sentiment for news
    news_sentiments = [_get_text_sentiment(h) for h in news_headlines]
    avg_news_sentiment = np.mean(news_sentiments) if news_sentiments else 0.0

    # Calculate average sentiment for tweets
    tweet_sentiments = [_get_text_sentiment(t) for t in tweets]
    avg_tweet_sentiment = np.mean(tweet_sentiments) if tweet_sentiments else 0.0

    # Calculate the weighted average
    blended_score = (avg_news_sentiment * news_weight) + (avg_tweet_sentiment * twitter_weight)

    return blended_score

def get_sentiment_signal(blended_score: float) -> int:
    """
    Generates a trading signal based on the blended sentiment score.
    This implements a contrarian strategy.

    :param blended_score: The blended sentiment score from news and tweets.
    :return: 1 for BUY, -1 for SELL, 0 for NEUTRAL.
    """
    # Contrarian approach:
    if blended_score <= -0.5: # Extreme Fear -> BUY
        return 1
    elif blended_score >= 0.5: # Extreme Greed -> SELL
        return -1
    else:
        return 0
