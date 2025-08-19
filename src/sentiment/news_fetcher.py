import os
from newsapi import NewsApiClient

# --- SECURITY NOTE ---
# It is strongly recommended to use environment variables for API keys.
# Do not hardcode real API keys in the source code.
# For this placeholder, we are using a dummy key.
# To run this, get a free API key from newsapi.org and set it as an
# environment variable: export NEWS_API_KEY='your_key_here'
API_KEY = os.getenv('NEWS_API_KEY', 'YOUR_API_KEY_PLACEHOLDER')


def get_crypto_news(query='cryptocurrency', page_size=20):
    """
    Fetches recent news headlines for a given query from NewsAPI.

    :param query: The topic to search for (e.g., 'bitcoin', 'ethereum').
    :param page_size: The number of articles to return.
    :return: A dictionary with 'articles' (list of headlines) and 'totalResults' (int).
             Returns an empty dict on error.
    """
    if not API_KEY or API_KEY == 'YOUR_API_KEY_PLACEHOLDER':
        print("Warning: NewsAPI key not configured. Returning empty dict.")
        return {}

    try:
        newsapi = NewsApiClient(api_key=API_KEY)

        # Fetch top headlines related to the query
        top_headlines = newsapi.get_everything(
            q=query,
            language='en',
            sort_by='publishedAt',
            page_size=page_size
        )

        if top_headlines['status'] == 'ok':
            articles = top_headlines.get('articles', [])
            headlines = [article['title'] for article in articles if article and article.get('title')]
            return {
                'articles': headlines,
                'totalResults': top_headlines.get('totalResults', 0)
            }
        else:
            # Handle potential API errors if status is not 'ok'
            print(f"Error from NewsAPI: {top_headlines.get('message')}")
            return {}

    except Exception as e:
        print(f"An exception occurred while fetching news: {e}")
        return {}
