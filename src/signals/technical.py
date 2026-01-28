import pandas as pd
import pandas_ta as ta
import logging
from src.data.context import MarketDataContext

logger = logging.getLogger(__name__)

def get_technical_signal(context: MarketDataContext, params: dict) -> int:
    """
    Generates a trading signal based on a confluence of technical indicators
    calculated on-the-fly using dynamically provided parameters.
    """
    logger.debug(f"Executing {__name__}.get_technical_signal...")
    # Extraer parámetros con valores por defecto por si no se proporcionan
    rsi_len = params.get('rsi_len', 14)
    sma_len = params.get('sma_len', 50)
    bband_len = params.get('bband_len', 20)
    confluence_n_signals = params.get('confluence_n_signals', 2)
    logger.debug(f"Technical signal params: rsi_len={rsi_len}, sma_len={sma_len}, bband_len={bband_len}, confluence_n={confluence_n_signals}")

    df = context.price_df.copy() # Trabajar con una copia para no modificar el original

    # Requisito mínimo de datos para el indicador más largo
    min_data_len = max(rsi_len, sma_len, bband_len)
    if df.empty or len(df) < min_data_len:
        logger.warning(f"Not enough data ({len(df)}) for technical analysis with longest indicator ({min_data_len}). Returning NEUTRAL.")
        logger.debug(f"{__name__}.get_technical_signal completed. Result: 0")
        return 0

    # --- Calcular indicadores sobre la marcha o Reutilizar ---
    # Asegurarse de que las columnas son minúsculas para pandas_ta
    df.rename(columns={
        'openPriceUsd': 'open',
        'highPriceUsd': 'high',
        'lowPriceUsd': 'low',
        'closePriceUsd': 'close'
    }, inplace=True)

    # Bolt Optimization: Check if indicators already exist in the dataframe to avoid re-calculation
    sma_col = f"SMA_{sma_len}"
    if sma_col in df.columns:
        logger.info(f"⚡ Bolt: Reusing existing {sma_col} from context.")
        sma_val = df[sma_col].iloc[-1]
    else:
        sma_val = ta.sma(df['close'], length=sma_len).iloc[-1]

    rsi_col = f"RSI_{rsi_len}"
    if rsi_col in df.columns:
        logger.info(f"⚡ Bolt: Reusing existing {rsi_col} from context.")
        rsi_val = df[rsi_col].iloc[-1]
    else:
        rsi_val = ta.rsi(df['close'], length=rsi_len).iloc[-1]

    # Bollinger Bands check
    bbl_col = f"BBL_{bband_len}_2.0"
    bbu_col = f"BBU_{bband_len}_2.0"

    if bbl_col in df.columns and bbu_col in df.columns:
        logger.info(f"⚡ Bolt: Reusing existing Bollinger Bands ({bband_len}) from context.")
        bbl_val = df[bbl_col].iloc[-1]
        bbu_val = df[bbu_col].iloc[-1]
    else:
        bbands = ta.bbands(df['close'], length=bband_len, std=2)
        if bbands is None or bbands.empty:
            logger.warning("Could not calculate Bollinger Bands. Returning NEUTRAL.")
            logger.debug(f"{__name__}.get_technical_signal completed. Result: 0")
            return 0 # No se pudieron calcular las bandas

        # Column names can be inconsistent in pandas-ta, so we find them dynamically
        lower_band_col = next((col for col in bbands.columns if col.startswith('BBL')), None)
        upper_band_col = next((col for col in bbands.columns if col.startswith('BBU')), None)

        if not lower_band_col or not upper_band_col:
            logger.warning(f"Could not find Bollinger Band columns in {bbands.columns}. Returning NEUTRAL.")
            return 0

        bbl_val = bbands[lower_band_col].iloc[-1]
        bbu_val = bbands[upper_band_col].iloc[-1]

    # Último precio de cierre
    latest_close = df['close'].iloc[-1]

    # Comprobar si alguno de los indicadores es NaN
    if pd.isna(sma_val) or pd.isna(rsi_val) or pd.isna(bbl_val):
        logger.warning(f"One or more technical indicators are NaN. Returning NEUTRAL. (SMA={sma_val}, RSI={rsi_val}, BBL={bbl_val})")
        logger.debug(f"{__name__}.get_technical_signal completed. Result: 0")
        return 0

    # --- Definir condiciones de Compra/Venta ---
    buy_signals = 0
    sell_signals = 0

    # 1. Señal de Tendencia (SMA)
    if latest_close > sma_val:
        buy_signals += 1
        logger.info("Technical signal: Close > SMA -> BUY")
    elif latest_close < sma_val:
        sell_signals += 1
        logger.info("Technical signal: Close < SMA -> SELL")

    # 2. Señal de Momentum (RSI)
    if rsi_val < 30: # Sobreventa
        buy_signals += 1
        logger.info(f"Technical signal: RSI ({rsi_val:.2f}) < 30 -> BUY")
    elif rsi_val > 70: # Sobrecompra
        sell_signals += 1
        logger.info(f"Technical signal: RSI ({rsi_val:.2f}) > 70 -> SELL")

    # 3. Señal de Volatilidad (Bollinger Bands)
    if latest_close <= bbl_val:
        buy_signals += 1
        logger.info(f"Technical signal: Close <= BBL ({bbl_val:.2f}) -> BUY")
    elif latest_close >= bbu_val:
        sell_signals += 1
        logger.info(f"Technical signal: Close >= BBU ({bbu_val:.2f}) -> SELL")

    # --- Comprobación Final de Confluencia ---
    result = 0
    if buy_signals >= confluence_n_signals:
        logger.info(f"Technical confluence met for BUY ({buy_signals}/{confluence_n_signals}). Signal: 1")
        result = 1  # BUY
    elif sell_signals >= confluence_n_signals:
        logger.info(f"Technical confluence met for SELL ({sell_signals}/{confluence_n_signals}). Signal: -1")
        result = -1 # SELL

    logger.debug(f"{__name__}.get_technical_signal completed. Result: {result}")
    return result
