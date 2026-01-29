import numpy as np
import pandas as pd
import logging

logger = logging.getLogger(__name__)

def analyze_onchain_data(data: dict, window: int = 14) -> dict:
    """
    Analyzes on-chain data from the unified Santiment response.
    Calculates the netflow and whale transaction anomalies.
    """
    logger.debug(f"Executing {__name__}.analyze_onchain_data...")
    metrics = {
        'latest_netflow': None,
        'mean_netflow': None,
        'std_dev_netflow': None,
        'latest_whale_100k': None,
        'mean_whale_100k': None,
        'std_dev_whale_100k': None,
        'z_score_whale_100k': None,
        'latest_whale_1m': None,
        'mean_whale_1m': None,
        'std_dev_whale_1m': None,
        'z_score_whale_1m': None
    }

    try:
        # --- NETFLOW ANALYSIS ---
        inflow_df = pd.DataFrame(data.get('exchange_inflow', []))
        outflow_df = pd.DataFrame(data.get('exchange_outflow', []))

        if not inflow_df.empty and not outflow_df.empty:
            # Merge the dataframes on datetime
            df = pd.merge(inflow_df, outflow_df, on='datetime', suffixes=('_in', '_out'))
            df['netflow'] = df['value_in'] - df['value_out']

            if len(df) >= window:
                # Calculate anomalies on the netflow
                latest_value = df['netflow'].iloc[-1]
                historical_values = df['netflow'].iloc[-window-1:-1]

                mean = np.mean(historical_values)
                std_dev = np.std(historical_values)

                metrics['latest_netflow'] = latest_value
                metrics['mean_netflow'] = mean
                metrics['std_dev_netflow'] = std_dev
            else:
                logger.warning(f"Not enough on-chain netflow data ({len(df)}) for window {window}.")

        else:
             logger.warning("On-chain inflow/outflow data is empty.")

        # --- WHALE ANALYSIS ---
        for key in ['whale_100k', 'whale_1m']:
            whale_data = data.get(key, [])
            if not whale_data:
                continue

            w_df = pd.DataFrame(whale_data)
            if w_df.empty or 'value' not in w_df.columns:
                continue

            if len(w_df) >= window:
                latest_val = w_df['value'].iloc[-1]
                hist_vals = w_df['value'].iloc[-window-1:-1]

                mean_val = np.mean(hist_vals)
                std_val = np.std(hist_vals)

                metrics[f'latest_{key}'] = latest_val
                metrics[f'mean_{key}'] = mean_val
                metrics[f'std_dev_{key}'] = std_val

                if std_val > 0:
                    metrics[f'z_score_{key}'] = (latest_val - mean_val) / std_val
                else:
                    metrics[f'z_score_{key}'] = 0.0
            else:
                 logger.warning(f"Not enough {key} data ({len(w_df)}) for window {window}.")

    except (TypeError, KeyError, IndexError, pd.errors.EmptyDataError) as e:
        logger.error(f"Fallo en {__name__} al analizar datos on-chain: {e}", exc_info=True)

    logger.debug(f"{__name__}.analyze_onchain_data completed. Metrics calculated.")
    return metrics
