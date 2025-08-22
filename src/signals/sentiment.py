from src.config.manager import ConfigManager

def get_sentiment_signal(metrics: dict, vader_score: float = 0.0) -> int:
    """
    Generates a trading signal by fusing Santiment's sentiment_balance
    with a VADER score from news headlines.
    This implements a contrarian strategy.

    :param metrics: A dictionary with the 'sentiment_balance'.
    :param vader_score: The sentiment score from VADER analysis.
    :return: 1 for BUY, -1 for SELL, 0 for NEUTRAL.
    """
    config_manager = ConfigManager()
    weights = config_manager.get_sentiment_fusion_weights()
    threshold = config_manager.get_extreme_sentiment_threshold()

    santiment_score = metrics.get('sentiment_balance') or 0.0

    # Handle cases where a score might be None
    vader_score = vader_score or 0.0

    # Fusion calculation
    fused_score = (santiment_score * weights.get('santiment', 0.5)) + \
                  (vader_score * weights.get('vader', 0.5))

    print("--- Sentiment Fusion Analysis ---")
    print(f"  Santiment Score: {santiment_score:.4f} (Weight: {weights.get('santiment', 0.5)})")
    print(f"  VADER Score:     {vader_score:.4f} (Weight: {weights.get('vader', 0.5)})")
    print(f"  Fused Score:     {fused_score:.4f}")
    print(f"  Contrarian Threshold: +/- {threshold}")
    print("---------------------------------")


    # Contrarian approach:
    # Extreme Fear (very negative fused score) -> BUY
    if fused_score <= -threshold:
        print("SENTIMENT SIGNAL: BUY (Contrarian to extreme fear)")
        return 1
    # Extreme Greed (very positive fused score) -> SELL
    elif fused_score >= threshold:
        print("SENTIMENT SIGNAL: SELL (Contrarian to extreme greed)")
        return -1
    else:
        print("SENTIMENT SIGNAL: NEUTRAL")
        return 0
