import os
import requests
import logging
from typing import Dict, Any, Optional
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

@retry_with_backoff(retries=3, backoff_in_seconds=5)
def get_sentiment_score(currency: str = "BTC", filter_type: str = "hot") -> Optional[Dict[str, Any]]:
    """
    Fetches sentiment data from CryptoPanic API.
    
    Args:
        currency: The currency symbol to filter by (e.g., BTC).
        filter_type: Filter for posts ('rising', 'hot', 'bullish', 'bearish', 'important').
        
    Returns:
        A dictionary with 'score' (normalized -1 to 1) and raw data, or None if failed.
    """
    api_key = os.getenv("CRYPTOPANIC_API_KEY")
    if not api_key:
        logger.warning("CRYPTOPANIC_API_KEY not found. Skipping CryptoPanic sentiment.")
        return None

    url = "https://cryptopanic.com/api/v1/posts/"
    # Try using full slug if symbol is BTC for better compatibility
    api_currency = "bitcoin" if currency.upper() == "BTC" else currency.lower()
    
    params = {
        "auth_token": api_key,
        "currencies": api_currency,
        "filter": filter_type,
        "public": "true"
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        posts = data.get("results", [])
        if not posts:
            logger.warning(f"No posts found on CryptoPanic for {currency}.")
            return {"score": 0.0, "headlines": []}

        # Calculate "Hype/Panic" Score based on votes
        total_bullish = 0
        total_bearish = 0
        total_important = 0
        headlines = []

        for post in posts:
            votes = post.get("votes", {})
            total_bullish += votes.get("positive", 0)
            total_bearish += votes.get("negative", 0)
            total_important += votes.get("important", 0)
            headlines.append(post.get("title", ""))

        total_votes = total_bullish + total_bearish
        
        # Normalized Score (-1 to 1)
        # We weigh "important" votes as an amplifier
        if total_votes > 0:
            raw_score = (total_bullish - total_bearish) / total_votes
            # Importance multiplier (capped at 1.5x)
            importance_factor = 1 + min(0.5, (total_important / len(posts)))
            final_score = max(-1.0, min(1.0, raw_score * importance_factor))
        else:
            final_score = 0.0

        logger.info(f"CryptoPanic Analysis ({currency}): Bullish={total_bullish}, Bearish={total_bearish}, Important={total_important} -> Score={final_score:.4f}")
        
        return {
            "score": final_score,
            "headlines": headlines[:5] # Return top 5 headlines for LLM context
        }

    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching CryptoPanic data: {e}")
        return None
