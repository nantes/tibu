import pandas as pd
import pandas_ta as ta
from src.data.context import MarketDataContext

def get_technical_signal(context: MarketDataContext, params: dict) -> int:
    """
    Generates a trading signal based on a confluence of technical indicators
    calculated on-the-fly using dynamically provided parameters.
    """
    # Extraer parámetros con valores por defecto por si no se proporcionan
    rsi_len = params.get('rsi_len', 14)
    sma_len = params.get('sma_len', 50)
    bband_len = params.get('bband_len', 20)
    confluence_n_signals = params.get('confluence_n_signals', 2)

    df = context.price_df.copy() # Trabajar con una copia para no modificar el original

    # Requisito mínimo de datos para el indicador más largo
    min_data_len = max(rsi_len, sma_len, bband_len)
    if df.empty or len(df) < min_data_len:
        return 0

    # --- Calcular indicadores sobre la marcha ---
    # Asegurarse de que las columnas son minúsculas para pandas_ta
    df.rename(columns={'Open': 'open', 'High': 'high', 'Low': 'low', 'Close': 'close', 'Volume': 'volume'}, inplace=True)

    # Calcular SMA
    sma_val = ta.sma(df['close'], length=sma_len).iloc[-1]

    # Calcular RSI
    rsi_val = ta.rsi(df['close'], length=rsi_len).iloc[-1]

    # Calcular Bollinger Bands
    bbands = ta.bbands(df['close'], length=bband_len)
    if bbands is None or bbands.empty:
        return 0 # No se pudieron calcular las bandas

    bbl_val = bbands[f'BBL_{bband_len}_2.0'].iloc[-1]
    bbu_val = bbands[f'BBU_{bband_len}_2.0'].iloc[-1]

    # Último precio de cierre
    latest_close = df['close'].iloc[-1]

    # Comprobar si alguno de los indicadores es NaN
    if pd.isna(sma_val) or pd.isna(rsi_val) or pd.isna(bbl_val):
        return 0

    # --- Definir condiciones de Compra/Venta ---
    buy_signals = 0
    sell_signals = 0

    # 1. Señal de Tendencia (SMA)
    if latest_close > sma_val:
        buy_signals += 1
    elif latest_close < sma_val:
        sell_signals += 1

    # 2. Señal de Momentum (RSI)
    if rsi_val < 30: # Sobreventa
        buy_signals += 1
    elif rsi_val > 70: # Sobrecompra
        sell_signals += 1

    # 3. Señal de Volatilidad (Bollinger Bands)
    if latest_close <= bbl_val:
        buy_signals += 1
    elif latest_close >= bbu_val:
        sell_signals += 1

    # --- Comprobación Final de Confluencia ---
    if buy_signals >= confluence_n_signals:
        return 1  # BUY
    elif sell_signals >= confluence_n_signals:
        return -1 # SELL
    else:
        return 0  # NEUTRAL
