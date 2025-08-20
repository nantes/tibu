import os
from newsapi import NewsApiClient

# The API key check is now handled by the caller in main.py
# API_KEY = os.getenv('NEWS_API_KEY', 'YOUR_API_KEY_PLACEHOLDER')

def get_crypto_news(query: str = 'cryptocurrency', page_size: int = 20, client=None):
    """
    Fetches recent news headlines for a given query from NewsAPI.

    :param query: The topic to search for (e.g., 'bitcoin', 'ethereum').
    :param page_size: The number of articles to return.
    :param client: An API client instance. If None, this function will fail.
    :return: A dictionary with 'articles' (list of headlines) and 'totalResults' (int).
             Returns an empty dict on error.
    """
    if not client:
        # This function now requires a client to be injected.
        raise ValueError("API client must be provided.")

    try:
        # Fetch top headlines related to the query
        top_headlines = client.get_everything(
            q=query,
            language='en',
            sort_by='publishedAt',
            page_size=page_size
        )

        if top_headlines.get('status') == 'ok':
            articles = top_headlines.get('articles', [])
            headlines = [article['title'] for article in articles if article and article.get('title')]
            return {
                'articles': headlines,
                'totalResults': top_headlines.get('totalResults', 0)
            }
        else:
            print(f"Error from NewsAPI: {top_headlines.get('message')}")
            return {}

    except Exception as e:
        print(f"An exception occurred while fetching news: {e}")
        return {}
