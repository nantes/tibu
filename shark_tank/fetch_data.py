import san
import pandas as pd
import requests
import os
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Configuración de logs
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Cargar variables de entorno
load_dotenv()
api_key = os.getenv("SANTIMENT_API_KEY")
if api_key:
    san.ApiConfig.api_key = api_key
else:
    logger.warning("SANTIMENT_API_KEY no encontrada en .env. El fetch de Santiment podría fallar o estar limitado.")

def fetch_santiment_metric(slug, metric, start, end, interval="1d"):
    logger.info(f"Fetching {metric} for {slug}...")
    try:
        return san.get(f"{metric}/{slug}", from_date=start, to_date=end, interval=interval)
    except Exception as e:
        logger.error(f"Error fetching {metric} for {slug}: {e}")
        return pd.DataFrame()

def fetch_fng_history():
    logger.info("Fetching Fear & Greed Index history...")
    url = "https://api.alternative.me/fng/?limit=0"
    try:
        response = requests.get(url)
        data = response.json()['data']
        df = pd.DataFrame(data)
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')
        df.set_index('datetime', inplace=True)
        df = df[['value']].rename(columns={'value': 'fear_greed'})
        df.index = df.index.tz_localize('UTC')
        return df
    except Exception as e:
        logger.error(f"Error fetching F&G: {e}")
        return pd.DataFrame()

def main():
    if not os.path.exists('shark_tank/data'):
        os.makedirs('shark_tank/data')

    slugs = ["bitcoin", "ethereum", "solana"]
    end_date = datetime.now()
    start_date = end_date - timedelta(days=2*365)

    start_str = start_date.strftime('%Y-%m-%d')
    end_str = end_date.strftime('%Y-%m-%d')

    master_dfs = {}

    for slug in slugs:
        logger.info(f"--- PROCESANDO {slug.upper()} ---")

        # 1. OHLCV (Base)
        ohlcv = fetch_santiment_metric(slug, "ohlcv", start_str, end_str)
        if ohlcv.empty:
            logger.error(f"No se pudo obtener OHLCV para {slug}. Saltando.")
            continue

        # Renombrar columnas de Santiment a algo más amigable
        ohlcv.rename(columns={
            'openPriceUsd': 'open',
            'highPriceUsd': 'high',
            'lowPriceUsd': 'low',
            'closePriceUsd': 'close',
            'volume': 'volume'
        }, inplace=True)

        # 2. Métricas Adicionales
        metrics = [
            "sentiment_balance_total",
            "social_volume_total",
            "exchange_inflow",
            "exchange_outflow",
            "funding_rates_aggregated",
            "open_interest"
        ]

        for metric in metrics:
            m_df = fetch_santiment_metric(slug, metric, start_str, end_str)
            if not m_df.empty:
                # Sanity check: Santiment returns 'value' column for these
                if 'value' in m_df.columns:
                    ohlcv = ohlcv.join(m_df[['value']].rename(columns={'value': metric}), how='left')
                else:
                    logger.warning(f"Métrica {metric} no tiene columna 'value'. Columnas: {m_df.columns}")

        # Guardar individualmente
        ohlcv.to_csv(f"shark_tank/data/{slug}_full_2y.csv")
        master_dfs[slug] = ohlcv

    # 3. Fear & Greed (Global)
    fng_df = fetch_fng_history()

    # 4. Construir Master Backtest (Bitcoin centrista + otros para ecosistema)
    if "bitcoin" in master_dfs:
        btc_master = master_dfs["bitcoin"]

        # Unir F&G
        btc_master = btc_master.join(fng_df, how='left')

        # Unir Close de otros para Ecosistema
        for slug in ["ethereum", "solana"]:
            if slug in master_dfs:
                btc_master = btc_master.join(master_dfs[slug][['close']].rename(columns={'close': f'{slug}_close'}), how='left')

        # Forward fill para huecos
        btc_master.ffill(inplace=True)

        output_path = "shark_tank/data/bitcoin_master_backtest.csv"
        btc_master.to_csv(output_path)
        logger.info(f"¡EXITO! Dataset maestro guardado en {output_path}")
    else:
        logger.error("No se pudo generar el dataset maestro porque Bitcoin falló.")

if __name__ == "__main__":
    main()
