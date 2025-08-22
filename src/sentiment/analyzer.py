from src.config.manager import ConfigManager

def analyze_sentiment_data(data: dict) -> dict:
    """
    Analyzes sentiment data from the unified Santiment response.
    It primarily extracts the latest sentiment balance.
    """
    metrics = {
        'sentiment_balance': 0.0, # Default to 0.0
        'social_volume': 0.0
    }
    try:
        sentiment_balance_data = data.get('sentiment_balance', [])
        if sentiment_balance_data:
            # Ensure value is a float, handle potential None from API
            value = sentiment_balance_data[-1].get('value')
            if value is not None:
                metrics['sentiment_balance'] = float(value)

        social_volume_data = data.get('social_volume', [])
        if social_volume_data:
            value = social_volume_data[-1].get('value')
            if value is not None:
                metrics['social_volume'] = float(value)

    except (TypeError, KeyError, IndexError, ValueError) as e:
        print(f"Error analyzing sentiment data: {e}")
        # Ensure defaults are set in case of error
        metrics['sentiment_balance'] = 0.0
        metrics['social_volume'] = 0.0


    return metrics
