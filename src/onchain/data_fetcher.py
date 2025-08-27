import requests
import logging

logger = logging.getLogger(__name__)

CRYPTOQUANT_NETFLOW_URL = "https://api.cryptoquant.com/v1/btc/exchange-flow/netflow/daily"

def get_exchange_netflow_data() -> list:
    """
    Fetches the historical daily netflow of BTC on all exchanges from CryptoQuant.

    :return: A list of data points, where each point is a dict with 't' and 'v'.
             Returns an empty list if an error occurs.
    """
    logger.debug(f"Executing {__name__}.get_exchange_netflow_data...")
    try:
        response = requests.get(CRYPTOQUANT_NETFLOW_URL, timeout=15)
        response.raise_for_status()
        api_data = response.json()

        if api_data.get('result') != 'ok':
            raise ValueError(f"CryptoQuant API returned a non-ok status: {api_data}")

        result = api_data.get('data', [])
        logger.debug(f"{__name__}.get_exchange_netflow_data completed successfully. {len(result)} records found.")
        return result

    except Exception as e:
        logger.error(f"Fallo en {__name__} al obtener datos de netflow: {e}")
        return []
