import pandas as pd
import pandas_ta as ta

def get_normalized_atr(price_df: pd.DataFrame, length: int = 14) -> float:
    """
    Calculates the Normalized Average True Range (NATR).

    Args:
        price_df: DataFrame with price data, must contain 'high', 'low', 'close' columns.
        length: The period for the ATR calculation.

    Returns:
        The normalized ATR as a percentage.
    """
    if price_df.empty or not all(col in price_df.columns for col in ['high', 'low', 'close']):
        return 0.0

    # Create a copy to work with, preventing modification of the original DataFrame
    df = price_df.copy()

    # Calculate ATR using pandas-ta
    df.ta.atr(length=length, append=True)

    # Normalize ATR
    atr_col = f'ATRr_{length}'
    if atr_col not in df.columns or df[atr_col].isnull().all():
        return 0.0

    # Ensure there's a valid close price to avoid division by zero
    last_close = df['close'].iloc[-1]
    if last_close == 0:
        return 0.0

    normalized_atr = df[atr_col].iloc[-1] / last_close * 100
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
