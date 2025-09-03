import os
import logging
import requests
from typing import List, Optional

logger = logging.getLogger(__name__)

STOCKTWITS_API_URL = "https://api.stocktwits.com/api/2/streams/symbol/{symbol}.json"

class SocialFetcher:
    """
    A class to fetch messages for a given asset symbol from Stocktwits.
    """
    def __init__(self):
        """Initializes the SocialFetcher, getting the access token from env."""
        self.access_token = os.getenv('STOCKTWITS_ACCESS_TOKEN')
        if not self.access_token:
            logger.warning("STOCKTWITS_ACCESS_TOKEN is not set. API calls will likely fail with 403 Forbidden.")
        logger.debug("SocialFetcher initialized.")

    def fetch_social_messages_for_asset(self, asset_symbol: str, limit: int = 30) -> List[str]:
        """
        Fetches recent messages for a given asset symbol from Stocktwits.

        Args:
            asset_symbol (str): The symbol of the asset to search for (e.g., "BTC.X").
            limit (int): The maximum number of messages to return.

        Returns:
            List[str]: A list of message bodies. Returns an empty list if an error occurs.
        """
        if not asset_symbol:
            logger.warning("Asset symbol is missing. Cannot fetch social messages.")
            return []

        if not self.access_token:
            logger.error("Cannot fetch from Stocktwits: access token is not configured.")
            return []

        logger.info(f"Fetching new messages for {asset_symbol} from Stocktwits API...")
        url = STOCKTWITS_API_URL.format(symbol=asset_symbol)

        headers = {
            'Authorization': f'Bearer {self.access_token}'
        }
        params = {'limit': limit}

        try:
            response = requests.get(url=url, headers=headers, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()

            if 'messages' in data and data['messages']:
                message_bodies = [message['body'] for message in data['messages'] if 'body' in message]
                logger.info(f"Successfully fetched {len(message_bodies)} new messages for {asset_symbol}.")
                return message_bodies
            else:
                logger.info(f"No messages found for {asset_symbol} in the API response.")
                return []

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching Stocktwits data for {asset_symbol}: {e}", exc_info=True)
            return []
        except (KeyError, ValueError) as e:
            logger.error(f"Error parsing Stocktwits JSON response for {asset_symbol}: {e}", exc_info=True)
            return []
