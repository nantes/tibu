import math

def calculate_position_size(account_balance_usdt: float, risk_per_trade_pct: float, entry_price: float, stop_loss_price: float, symbol: str) -> float:
    """
    Calculates the position size based on a risk percentage of the total equity.

    Args:
        account_balance_usdt (float): The total account balance in USDT.
        risk_per_trade_pct (float): The percentage of the account to risk on a single trade.
        entry_price (float): The entry price of the asset.
        stop_loss_price (float): The stop-loss price for the trade.
        symbol (str): The trading symbol (e.g., 'BTC_USDT') to determine rounding precision.

    Returns:
        float: The calculated position size (quantity) rounded to the appropriate precision.
    """
    if entry_price == stop_loss_price:
        return 0.0

    risk_amount_usdt = account_balance_usdt * risk_per_trade_pct
    usdt_per_tick = abs(entry_price - stop_loss_price)

    if usdt_per_tick == 0:
        return 0.0

    quantity = risk_amount_usdt / usdt_per_tick

    # Adjust rounding precision based on the symbol
    if "BTC" in symbol:
        precision = 3
    elif "ETH" in symbol:
        precision = 2
    else:
        precision = 1  # Default for other altcoins

    return round(quantity, precision)
