import os
import logging
import requests
from typing import List, Optional
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

logger = logging.getLogger(__name__)

STOCKTWITS_API_URL = "https://api.stocktwits.com/api/2/streams/symbol/{symbol}.json"

def get_sentiment_score(asset_symbol: str, limit: int = 30) -> Optional[float]:
    """
    Fetches messages from Stocktwits for a given asset and calculates
    the average VADER sentiment score.

    Args:
        asset_symbol: The symbol of the asset (e.g., "BTC.X").
        limit: The maximum number of messages to fetch.

    Returns:
        The average sentiment score as a float between -1 and 1, or None on failure.
    """
    access_token = os.getenv('STOCKTWITS_ACCESS_TOKEN')
    if not access_token:
        logger.error("Cannot fetch from Stocktwits: STOCKTWITS_ACCESS_TOKEN is not configured.")
        return None

    logger.info(f"Fetching messages for {asset_symbol} from Stocktwits...")
    url = STOCKTWITS_API_URL.format(symbol=asset_symbol)
    headers = {'Authorization': f'Bearer {access_token}'}
    params = {'limit': limit}

    try:
        response = requests.get(url=url, headers=headers, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        messages = [msg['body'] for msg in data.get('messages', []) if 'body' in msg]
        if not messages:
            logger.info(f"No messages found for {asset_symbol}.")
            return 0.0  # Return neutral if no messages, not a failure.

        sid = SentimentIntensityAnalyzer()
        total_score = sum(sid.polarity_scores(msg)['compound'] for msg in messages)
        average_score = total_score / len(messages)

        logger.info(f"Successfully calculated Stocktwits sentiment for {asset_symbol}: {average_score:.4f}")
        return average_score

    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching Stocktwits data for {asset_symbol}: {e}")
        return None
    except (KeyError, ValueError) as e:
        logger.error(f"Error parsing Stocktwits JSON response for {asset_symbol}: {e}")
        return None
