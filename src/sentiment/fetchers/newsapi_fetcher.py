import os
import logging
from newsapi import NewsApiClient
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from typing import Optional, List

logger = logging.getLogger(__name__)

def get_texts(query: str, page_size: int = 100) -> List[str]:
    """
    Fetches raw news article titles and descriptions for a given query.
    This is the primary function for the NEXUS panic analyzer.

    Args:
        query: The search query for the news (e.g., "bitcoin" AND (war OR hack)).
        page_size: The number of articles to fetch. Fetches a larger number by default
                   to get a good sample for keyword analysis.

    Returns:
        A list of strings, where each string is a combination of an article's
        title and description. Returns an empty list on failure.
    """
    api_key = os.getenv('NEWS_API_KEY')
    if not api_key:
        logger.error("Cannot fetch from NewsAPI: NEWS_API_KEY is not configured.")
        return []

    logger.info(f"Fetching news texts for query: '{query}' from NewsAPI...")
    try:
        newsapi = NewsApiClient(api_key=api_key)
        all_articles = newsapi.get_everything(
            q=query,
            language='en',
            sort_by='publishedAt',
            page_size=page_size
        )

        articles = all_articles.get('articles', [])
        if not articles:
            logger.info(f"No news articles found for query: '{query}'.")
            return []

        # Combine title and description for a richer text to scan for keywords
        texts = []
        for article in articles:
            title = article.get('title', '')
            description = article.get('description', '')
            if title and description:
                texts.append(f"{title}. {description}")

        logger.info(f"Successfully fetched {len(texts)} texts from NewsAPI for query '{query}'.")
        return texts

    except Exception as e:
        logger.error(f"Error fetching news texts for query '{query}': {e}", exc_info=True)
        return []

def get_sentiment_score(query: str, page_size: int = 20) -> Optional[float]:
    """
    DEPRECATED: This function is part of the old Tibu sentiment system.
    NEXUS uses get_texts() to perform keyword analysis directly.

    Fetches news headlines for a given query and calculates the average
    VADER sentiment score.
    """
    logger.warning("DEPRECATION WARNING: get_sentiment_score is called. NEXUS has migrated to get_texts().")

    texts = get_texts(query, page_size)
    if not texts:
        return 0.0

    sid = SentimentIntensityAnalyzer()

    # In the new implementation, texts are 'title. description', so we just analyze them directly
    total_score = sum(sid.polarity_scores(text)['compound'] for text in texts)
    average_score = total_score / len(texts)

    logger.info(f"Successfully calculated legacy NewsAPI sentiment for '{query}': {average_score:.4f}")
    return average_score
