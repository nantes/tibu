import os
import requests
import time
import logging
from typing import List, Dict, Optional
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

class WhaleAlertFetcher:
    """
    Fetcher for Whale Alert API transactions.
    """
    BASE_URL = "https://api.whale-alert.io/v1/transactions"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("WHALE_ALERT_API_KEY")
        if not self.api_key:
            logger.warning("No Whale Alert API Key found in environment variables (WHALE_ALERT_API_KEY).")

    @retry_with_backoff(retries=3, backoff_in_seconds=2)
    def fetch_transactions(self, slug: str, min_value_usd: int, start_time: int) -> List[Dict]:
        """
        Fetches transactions from Whale Alert API.

        Args:
            slug: The asset slug (e.g., 'bitcoin'). Used as 'currency' parameter.
            min_value_usd: Minimum transaction value in USD.
            start_time: Unix timestamp for the start of the search window.

        Returns:
            List of transaction dictionaries.
        """
        if not self.api_key:
            logger.warning("Cannot fetch Whale Alert transactions: API Key is missing.")
            return []

        # Whale Alert uses 'currency' parameter which often matches the slug (e.g. bitcoin, ethereum)
        # We assume slug is compatible.

        params = {
            "api_key": self.api_key,
            "start": start_time,
            "min_value": min_value_usd,
            "currency": slug
        }

        try:
            logger.debug(f"Fetching Whale Alert transactions for {slug} since {start_time}...")
            response = requests.get(self.BASE_URL, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()

            # Whale Alert success check
            if data.get("result") == "success":
                transactions = data.get("transactions", [])
                logger.info(f"Fetched {len(transactions)} Whale Alert transactions for {slug}.")
                return transactions
            else:
                message = data.get("message", "Unknown error")
                logger.error(f"Whale Alert API Error: {message}")
                return []

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching Whale Alert data for {slug}: {e}")
            raise # Propagate to retry decorator
