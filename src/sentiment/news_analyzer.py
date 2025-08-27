import os
import logging
from newsapi import NewsApiClient
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

def fetch_asset_news(asset_slug: str) -> list[str]:
    """
    Fetches news headlines for a given asset.

    Args:
        asset_slug: The slug of the asset (e.g., "bitcoin").

    Returns:
        A list of news headlines. Returns an empty list on failure.
    """
    logger.debug(f"Executing {__name__}.fetch_asset_news for asset: {asset_slug}...")
    try:
        newsapi = NewsApiClient(api_key=os.getenv('NEWS_API_KEY'))
        # The newsapi-python client passes kwargs to the requests library.
        # We use `request_timeout` as specified by the library's usage patterns.
        all_articles = newsapi.get_everything(
            q=asset_slug,
            language='en',
            sort_by='publishedAt',
            page_size=20,
            request_timeout=15
        )
        headlines = [article['title'] for article in all_articles.get('articles', [])]
        logger.debug(f"{__name__}.fetch_asset_news completed successfully. Found {len(headlines)} headlines.")
        return headlines
    except Exception as e:
        logger.error(f"Fallo en {__name__} al obtener noticias para {asset_slug}: {e}")
        return []

def get_vader_sentiment_score(headlines: list[str]) -> float:
    """
    Calculates the average VADER sentiment score for a list of headlines.

    Args:
        headlines: A list of news headlines.

    Returns:
        The average sentiment score.
    """
    logger.debug(f"Executing {__name__}.get_vader_sentiment_score...")
    sid = SentimentIntensityAnalyzer()
    if not headlines:
        logger.debug(f"{__name__}.get_vader_sentiment_score completed. No headlines to analyze.")
        return 0.0

    sum_of_scores = 0
    for headline in headlines:
        sum_of_scores += sid.polarity_scores(headline)['compound']

    average_score = sum_of_scores / len(headlines)
    logger.debug(f"{__name__}.get_vader_sentiment_score completed successfully. Score: {average_score}")
    return average_score

if __name__ == "__main__":
    asset = "bitcoin"
    print(f"Fetching news for {asset}...")
    news_headlines = fetch_asset_news(asset)

    if news_headlines:
        print("\nRecent Headlines:")
        for i, headline in enumerate(news_headlines):
            print(f"{i+1}. {headline}")

        sentiment_score = get_vader_sentiment_score(news_headlines)
        print(f"\nAverage sentiment score: {sentiment_score}")
    else:
        print("No news found.")
