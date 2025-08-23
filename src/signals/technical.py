import pandas as pd
from src.data.context import MarketDataContext

def get_technical_signal(context: MarketDataContext) -> int:
    """
    Generates a trading signal based on a confluence of technical indicators
    using pre-computed data from the MarketDataContext.
    A signal is generated if at least 2 of 3 indicators agree.
    - Trend: Price vs. SMA(50)
    - Momentum: RSI(14)
    - Volatility: Bollinger Bands(20)
    """
    df = context.price_df
    if df.empty or len(df) < 50:  # Need at least 50 periods for SMA(50)
        return 0

    # Get the latest values from the context's DataFrame
    latest = df.iloc[-1]
    latest_close = latest['close']

    # Check for NaN values in the latest row for calculated indicators
    if pd.isna(latest['SMA_50']) or pd.isna(latest['RSI_14']) or pd.isna(latest['BBL_20_2.0']):
        return 0

    # --- Define Buy/Sell conditions for each indicator ---
    buy_signals = 0
    sell_signals = 0

    # 1. Trend Signal (SMA)
    if latest_close > latest['SMA_50']:
        buy_signals += 1
    elif latest_close < latest['SMA_50']:
        sell_signals += 1

    # 2. Momentum Signal (RSI)
    if latest['RSI_14'] < 30: # Oversold
        buy_signals += 1
    elif latest['RSI_14'] > 70: # Overbought
        sell_signals += 1

    # 3. Volatility Signal (Bollinger Bands)
    if latest_close <= latest['BBL_20_2.0']: # Touches or breaks below lower band
        buy_signals += 1
    elif latest_close >= latest['BBU_20_2.0']: # Touches or breaks above upper band
        sell_signals += 1

    # --- Final Confluence Check ---
    if buy_signals >= 2:
        return 1  # BUY
    elif sell_signals >= 2:
        return -1 # SELL
    else:
        return 0  # NEUTRAL
