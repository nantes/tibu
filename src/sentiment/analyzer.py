import numpy as np

# Define thresholds for what is considered an "extreme" sentiment balance
# This is a guess and would need to be calibrated based on real data.
EXTREME_SENTIMENT_THRESHOLD = 0.5

def analyze_sentiment_data(data: dict) -> dict:
    """
    Analyzes sentiment data from the unified Santiment response.
    It primarily extracts the latest sentiment balance.
    """
    metrics = {
        'sentiment_balance': None,
        'social_volume': None
    }
    try:
        sentiment_balance_data = data.get('sentiment_balance', [])
        if sentiment_balance_data:
            metrics['sentiment_balance'] = sentiment_balance_data[-1]['value']

        social_volume_data = data.get('social_volume', [])
        if social_volume_data:
            metrics['social_volume'] = social_volume_data[-1]['value']

    except (TypeError, KeyError, IndexError) as e:
        print(f"Error analyzing sentiment data: {e}")

    return metrics

def get_sentiment_signal(metrics: dict) -> int:
    """
    Generates a trading signal based on the Santiment sentiment_balance_total metric.
    This implements a contrarian strategy.

    :param metrics: A dictionary with the 'sentiment_balance'.
    :return: 1 for BUY, -1 for SELL, 0 for NEUTRAL.
    """
    sentiment_balance = metrics.get('sentiment_balance')

    if sentiment_balance is None:
        return 0

    # Contrarian approach:
    # Extreme Fear (very negative balance) -> BUY
    if sentiment_balance < -EXTREME_SENTIMENT_THRESHOLD:
        return 1
    # Extreme Greed (very positive balance) -> SELL
    elif sentiment_balance > EXTREME_SENTIMENT_THRESHOLD:
        return -1
    else:
        return 0
