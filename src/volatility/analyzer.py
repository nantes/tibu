from src.data.context import MarketDataContext

def get_normalized_atr(context: MarketDataContext, length: int = 14) -> float:
    """
    Calculates the Normalized Average True Range (NATR) using pre-computed
    indicator data from the MarketDataContext.

    Args:
        context: The MarketDataContext containing the price DataFrame with pre-computed ATR.
        length: The period for the ATR calculation (must match pre-computed value).

    Returns:
        The normalized ATR as a percentage.
    """
    df = context.price_df
    atr_col = f'ATRr_{length}'

    if df.empty or atr_col not in df.columns or df[atr_col].isnull().all():
        return 0.0

    # Ensure there's a valid close price to avoid division by zero
    last_close = df['close'].iloc[-1]
    if last_close == 0:
        return 0.0

    # Get the pre-calculated ATR from the DataFrame
    last_atr = df[atr_col].iloc[-1]

    normalized_atr = (last_atr / last_close) * 100
    return normalized_atr

def get_volatility_signal(normalized_atr: float, min_threshold_pct: float, max_threshold_pct: float) -> int:
    """
    Determines the volatility signal based on normalized ATR.

    Args:
        normalized_atr: The normalized ATR percentage.
        min_threshold_pct: The minimum volatility threshold.
        max_threshold_pct: The maximum volatility threshold.

    Returns:
        1 for favorable conditions, 0 for unfavorable conditions.
    """
    if normalized_atr < min_threshold_pct or normalized_atr > max_threshold_pct:
        return 0  # Unfavorable volatility
    return 1  # Favorable volatility
