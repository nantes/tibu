import pandas as pd
import logging
from src.data.context import MarketDataContext

logger = logging.getLogger(__name__)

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
    logger.debug(f"Executing {__name__}.detect_market_regime...")
    price_df = market_context.price_df
    sma_column_name = f'SMA_{long_term_sma_period}'

    if sma_column_name not in price_df.columns:
        logger.warning(f"Indicator '{sma_column_name}' not found in the MarketDataContext. Assuming regime 'Sideways'.")
        logger.debug(f"{__name__}.detect_market_regime completed. Result: Sideways")
        return "Sideways"

    # Get the latest close price and SMA value
    latest_close = price_df['close'].iloc[-1]
    latest_sma = price_df[sma_column_name].iloc[-1]

    if pd.isna(latest_sma):
        logger.warning(f"SMA value is NaN. Assuming regime 'Sideways'.")
        logger.debug(f"{__name__}.detect_market_regime completed. Result: Sideways")
        return "Sideways"

    # Define the upper and lower bands
    upper_band = latest_sma * (1 + threshold_pct)
    lower_band = latest_sma * (1 - threshold_pct)
    logger.debug(f"Regime bands: Lower={lower_band:.2f}, SMA={latest_sma:.2f}, Upper={upper_band:.2f}. Current Close={latest_close:.2f}")

    # Classify the market regime
    if latest_close > upper_band:
        result = "Uptrend"
    elif latest_close < lower_band:
        result = "Downtrend"
    else:
        result = "Sideways"

    logger.debug(f"{__name__}.detect_market_regime completed. Result: {result}")
    return result
