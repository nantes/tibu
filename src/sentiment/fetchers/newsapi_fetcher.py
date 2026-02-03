import os
import logging
import time
from newsapi import NewsApiClient
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from typing import Optional, Dict, Any
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

# State for frequency control
_last_fetch_time = 0
_cached_data = {"score": 0.0, "headlines": []}

@retry_with_backoff(retries=2)
def get_sentiment_score(query: str, page_size: int = 20, fetch_interval: int = 900) -> Optional[Dict[str, Any]]:
    """
    Fetches news headlines for a given query and calculates the average
    VADER sentiment score. Implements caching to respect API limits.

    Args:
        query: The search query for the news (e.g., "bitcoin").
        page_size: The number of articles to fetch.
        fetch_interval: Minimum time between API calls in seconds.

    Returns:
        A dictionary with 'score' and 'headlines', or None on failure.
    """
    global _last_fetch_time, _cached_data

    current_time = time.time()
    if current_time - _last_fetch_time < fetch_interval and _cached_data["headlines"]:
        logger.info(f"Using cached NewsAPI data (last fetch {int(current_time - _last_fetch_time)}s ago).")
        return _cached_data

    api_key = os.getenv('NEWS_API_KEY')
    if not api_key:
        logger.error("Cannot fetch from NewsAPI: NEWS_API_KEY is not configured.")
        return None

    logger.info(f"Fetching news for query: '{query}' from NewsAPI...")
    newsapi = NewsApiClient(api_key=api_key)
    try:
        all_articles = newsapi.get_everything(
            q=query,
            language='en',
            sort_by='publishedAt',
            page_size=page_size
        )
    except Exception as e:
        logger.warning(f"Failed to fetch news from NewsAPI: {e}. Skipping sentiment analysis.")
        return None

    headlines = [article['title'] for article in all_articles.get('articles', []) if article.get('title')]
    if not headlines:
        logger.info(f"No news headlines found for query: '{query}'.")
        _cached_data = {"score": 0.0, "headlines": []}
        _last_fetch_time = current_time
        return _cached_data

    sid = SentimentIntensityAnalyzer()
    total_score = sum(sid.polarity_scores(headline)['compound'] for headline in headlines)
    average_score = total_score / len(headlines)

    logger.info(f"Successfully calculated NewsAPI sentiment for '{query}': {average_score:.4f}")

    _cached_data = {
        "score": average_score,
        "headlines": headlines
    }
    _last_fetch_time = current_time
    return _cached_data
