import pandas as pd

import numpy as np

def get_technical_signal(df):
    """
    Generates a trading signal based on the price vs. SMA.

    :param df: DataFrame containing 'Close' and 'SMA_20' columns.
    :return: 'BUY', 'SELL', or 'NEUTRAL' signal string.
    """
    if df.empty or 'Close' not in df or 'SMA_20' not in df:
        return 'NEUTRAL'

    latest_close = df['Close'].iloc[-1]
    latest_sma = df['SMA_20'].iloc[-1]

    if np.isnan(latest_close) or np.isnan(latest_sma):
        return 'NEUTRAL'

    if latest_close > latest_sma:
        return 'BUY'
    elif latest_close < latest_sma:
        return 'SELL'
    else:
        return 'NEUTRAL'

def calculate_sma(df, window):
    """
    Calculates the Simple Moving Average (SMA) for a given DataFrame.

    :param df: The pandas DataFrame with price data. Must contain a 'Close' column.
    :param window: The window size for the SMA.
    :return: The DataFrame with the SMA column added.
    """
    column_name = f'SMA_{window}'
    df[column_name] = df['Close'].rolling(window=window).mean()
    return df
