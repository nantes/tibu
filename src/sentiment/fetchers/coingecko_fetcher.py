import requests
import logging
from typing import Dict, Any, Optional
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

@retry_with_backoff(retries=2, backoff_in_seconds=10)
def get_sentiment_score(asset_id: str = "bitcoin") -> Optional[Dict[str, Any]]:
    """
    Fetches 'Hype' metrics from CoinGecko Public API.
    
    Args:
        asset_id: The CoinGecko asset ID (e.g., 'bitcoin').
        
    Returns:
        A dictionary with 'score' (normalized -1 to 1) and raw data.
    """
    # 1. Trending Search (Global Hype)
    trending_url = "https://api.coingecko.com/api/v3/search/trending"
    
    try:
        response = requests.get(trending_url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        coins = data.get("coins", [])
        is_trending = False
        trending_rank = 999
        
        for item in coins:
            item_id = item.get("item", {}).get("id")
            if item_id == asset_id:
                is_trending = True
                trending_rank = item.get("item", {}).get("market_cap_rank")
                break
        
        # Scoring Logic:
        # If trending, it's high hype (score > 0).
        # We don't have bearish/bullish sentiment here, just "Attention".
        # High attention usually means volatility/frenzy.
        
        score = 0.0
        if is_trending:
            # Normalize based on rank (lower rank = higher hype/market cap impact)
            # This is a proxy for "Mainstream Hype"
            score = 0.8 if trending_rank < 10 else 0.5
            logger.info(f"CoinGecko: {asset_id} is TRENDING! Rank: {trending_rank}")
        else:
            score = 0.0 # Neutral / No special hype
            
        return {
            "score": score,
            "is_trending": is_trending,
            "headlines": [f"{asset_id} is trending on CoinGecko"] if is_trending else []
        }

    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching CoinGecko data: {e}")
        return None
