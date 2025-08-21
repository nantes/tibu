import requests

# Define API URLs
KRAKEN_TICKER_URL = "https://api.kraken.com/0/public/Ticker"
BYBIT_OI_URL = "https://api.bybit.com/v5/market/open-interest"
BYBIT_FUNDING_URL = "https://api.bybit.com/v5/market/funding/history"

def get_derivatives_data(kraken_pair: str, bybit_symbol: str) -> dict:
    """
    Fetches key derivatives data:
    1. Price information from Kraken (our source of truth for price).
    2. Open Interest data from Bybit.

    :param kraken_pair: The asset pair for Kraken (e.g., 'XBTUSD').
    :param bybit_symbol: The symbol for Bybit (e.g., 'BTCUSDT').
    :return: A dictionary containing the merged data.
    """
    # --- 1. Fetch Price from Kraken ---
    price_info = {}
    try:
        kraken_params = {'pair': kraken_pair}
        response = requests.get(KRAKEN_TICKER_URL, params=kraken_params)
        response.raise_for_status()
        kraken_data = response.json()
        if kraken_data.get('error'):
            raise ValueError(f"Kraken API error: {kraken_data['error']}")

        result = kraken_data.get('result')
        if not result:
            raise ValueError("Kraken response missing 'result' field.")

        actual_pair_key = next(iter(result))
        ticker_info = result[actual_pair_key]
        # Get today's open and last trade price
        price_info['open_price_today'] = float(ticker_info.get('o', 0))
        price_info['last_trade_price'] = float(ticker_info.get('c', [0])[0])

    except Exception as e:
        print(f"Failed to fetch price data from Kraken: {e}")
        # We can continue without price, the analyzer should handle it

    # --- 2. Fetch Open Interest from Bybit ---
    oi_info = {}
    try:
        bybit_params = {
            'category': 'linear',
            'symbol': bybit_symbol,
            'intervalTime': '1h', # Hourly open interest
            'limit': 2 # We need at least two points to see a change
        }
        response = requests.get(BYBIT_OI_URL, params=bybit_params)
        response.raise_for_status()
        bybit_data = response.json()
        if bybit_data.get('retCode') != 0:
            raise ValueError(f"Bybit API error: {bybit_data.get('retMsg')}")

        oi_list = bybit_data.get('result', {}).get('list', [])
        if len(oi_list) >= 2:
            # Bybit returns data from newest to oldest
            latest_oi = float(oi_list[0].get('openInterest', 0))
            previous_oi = float(oi_list[1].get('openInterest', 0))
            oi_info['latest_open_interest'] = latest_oi
            oi_info['previous_open_interest'] = previous_oi
        else:
            raise ValueError("Not enough Open Interest data points from Bybit.")

    except Exception as e:
        print(f"Failed to fetch Open Interest data from Bybit: {e}")

    # --- 3. Fetch Funding Rate from Bybit ---
    funding_info = {}
    try:
        bybit_params = {'category': 'linear', 'symbol': bybit_symbol, 'limit': 1}
        response = requests.get(BYBIT_FUNDING_URL, params=bybit_params)
        response.raise_for_status()
        bybit_data = response.json()
        if bybit_data.get('retCode') != 0:
            raise ValueError(f"Bybit API error: {bybit_data.get('retMsg')}")

        funding_list = bybit_data.get('result', {}).get('list', [])
        if funding_list:
            funding_info['funding_rate'] = float(funding_list[0].get('fundingRate', 0))
        else:
            raise ValueError("No Funding Rate data found from Bybit.")

    except Exception as e:
        print(f"Failed to fetch Funding Rate data from Bybit: {e}")

    # --- 4. Merge and Return ---
    # The ** operator merges dictionaries.
    return {**price_info, **oi_info, **funding_info}
