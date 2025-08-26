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
    try:
        response = requests.get(CRYPTOQUANT_NETFLOW_URL)
        response.raise_for_status()
        api_data = response.json()

        if api_data.get('result') != 'ok':
            raise ValueError(f"CryptoQuant API returned a non-ok status: {api_data}")

        return api_data.get('data', [])

    except requests.exceptions.RequestException as e:
        logger.error(f"An error occurred while fetching netflow data from CryptoQuant: {e}", exc_info=True)
        return []
    except (ValueError, KeyError) as e:
        logger.error(f"An error occurred while parsing netflow data from CryptoQuant: {e}", exc_info=True)
        return []
