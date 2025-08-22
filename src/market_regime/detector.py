import pandas as pd
import pandas_ta as ta

def detect_market_regime(price_df: pd.DataFrame, long_term_sma_period: int = 200, threshold_pct: float = 0.05) -> str:
    """
    Detects the market regime based on the price action relative to a long-term SMA.

    Args:
        price_df (pd.DataFrame): DataFrame with price data, must contain a 'close' column.
        long_term_sma_period (int): The period for the long-term Simple Moving Average.
        threshold_pct (float): The percentage threshold to define the bands around the SMA.

    Returns:
        str: The detected market regime: "Uptrend", "Downtrend", or "Sideways".
    """
    # Calculate the long-term SMA
    price_df.ta.sma(length=long_term_sma_period, append=True)

    # Get the latest close price and SMA value
    latest_close = price_df['close'].iloc[-1]
    sma_column_name = f'SMA_{long_term_sma_period}'
    latest_sma = price_df[sma_column_name].iloc[-1]

    # Define the upper and lower bands
    upper_band = latest_sma * (1 + threshold_pct)
    lower_band = latest_sma * (1 - threshold_pct)

    # Classify the market regime
    if latest_close > upper_band:
        return "Uptrend"
    elif latest_close < lower_band:
        return "Downtrend"
    else:
        return "Sideways"
