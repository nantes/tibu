import os
import logging
from newsapi import NewsApiClient
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from typing import Optional

logger = logging.getLogger(__name__)

def get_sentiment_score(query: str, page_size: int = 20) -> Optional[float]:
    """
    Fetches news headlines for a given query and calculates the average
    VADER sentiment score.

    Args:
        query: The search query for the news (e.g., "bitcoin").
        page_size: The number of articles to fetch.

    Returns:
        The average sentiment score as a float, or None on failure.
    """
    api_key = os.getenv('NEWS_API_KEY')
    if not api_key:
        logger.error("Cannot fetch from NewsAPI: NEWS_API_KEY is not configured.")
        return None

    logger.info(f"Fetching news for query: '{query}' from NewsAPI...")
    try:
        newsapi = NewsApiClient(api_key=api_key)
        all_articles = newsapi.get_everything(
            q=query,
            language='en',
            sort_by='publishedAt',
            page_size=page_size
        )

        headlines = [article['title'] for article in all_articles.get('articles', []) if article.get('title')]
        if not headlines:
            logger.info(f"No news headlines found for query: '{query}'.")
            return 0.0

        sid = SentimentIntensityAnalyzer()
        total_score = sum(sid.polarity_scores(headline)['compound'] for headline in headlines)
        average_score = total_score / len(headlines)

        logger.info(f"Successfully calculated NewsAPI sentiment for '{query}': {average_score:.4f}")
        return average_score

    except Exception as e:
        logger.error(f"Error fetching or processing news for query '{query}': {e}")
        return None
