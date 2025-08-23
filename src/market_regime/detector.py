import pandas as pd
import logging
from src.data.context import MarketDataContext

def detect_market_regime(market_context: MarketDataContext, long_term_sma_period: int = 200, threshold_pct: float = 0.05) -> str:
    """
    Detects the market regime based on the price action relative to a long-term SMA.

    Args:
        market_context (MarketDataContext): The market data context containing the price DataFrame with pre-computed indicators.
        long_term_sma_period (int): The period for the long-term Simple Moving Average.
        threshold_pct (float): The percentage threshold to define the bands around the SMA.

    Returns:
        str: The detected market regime: "Uptrend", "Downtrend", or "Sideways".
    """
    price_df = market_context.price_df
    sma_column_name = f'SMA_{long_term_sma_period}'

    if sma_column_name not in price_df.columns:
        logging.warning(f"Indicator '{sma_column_name}' not found in the MarketDataContext. Assuming regime 'Sideways'.")
        return "Sideways"

    # Get the latest close price and SMA value
    latest_close = price_df['close'].iloc[-1]
    latest_sma = price_df[sma_column_name].iloc[-1]

    if pd.isna(latest_sma):
        logging.warning(f"SMA value is NaN. Assuming regime 'Sideways'.")
        return "Sideways"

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
