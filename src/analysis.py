import pandas as pd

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
