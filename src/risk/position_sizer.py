import math
import logging

logger = logging.getLogger(__name__)

def calculate_position_size(account_balance_usdt: float, risk_per_trade_pct: float, entry_price: float, stop_loss_price: float, symbol: str, precision: int = None) -> float:
    """
    Calculates the position size based on a risk percentage of the total equity.

    Args:
        account_balance_usdt (float): The total account balance in USDT.
        risk_per_trade_pct (float): The percentage of the account to risk on a single trade.
        entry_price (float): The entry price of the asset.
        stop_loss_price (float): The stop-loss price for the trade.
        symbol (str): The trading symbol (e.g., 'BTCUSDT') to determine rounding precision.
        precision (int, optional): The rounding precision. If None, it uses a default mapping.

    Returns:
        float: The calculated position size (quantity) rounded to the appropriate precision.
    """
    logger.debug(f"Executing {__name__}.calculate_position_size...")
    if entry_price == stop_loss_price:
        logger.warning("Entry price and stop loss price are the same. Cannot calculate position size.")
        logger.debug(f"{__name__}.calculate_position_size completed. Result: 0.0")
        return 0.0

    risk_amount_usdt = account_balance_usdt * risk_per_trade_pct
    usdt_per_tick = abs(entry_price - stop_loss_price)

    if usdt_per_tick == 0:
        logger.warning("Difference between entry and stop loss is zero. Cannot calculate position size.")
        logger.debug(f"{__name__}.calculate_position_size completed. Result: 0.0")
        return 0.0

    quantity = risk_amount_usdt / usdt_per_tick
    logger.debug(f"Risk amount: {risk_amount_usdt:.2f} USDT, Risk per tick: {usdt_per_tick:.4f}, Raw quantity: {quantity}")

    # Determinamos la precisión si no se proporciona
    if precision is None:
        # Mapa de precisión mejorado (puedes expandir esto según sea necesario)
        precision_map = {
            "BTC": 5,
            "ETH": 4,
            "SOL": 2,
            "XRP": 1,
            "ADA": 1,
            "DOT": 1,
            "DOGE": 0,
            "SHIB": 0
        }

        precision = 2  # Valor predeterminado
        for key, val in precision_map.items():
            if key in symbol:
                precision = val
                break

    # Use math.floor to always round down to the specified precision
    factor = 10 ** precision
    rounded_quantity = math.floor(quantity * factor) / factor
    logger.debug(f"{__name__}.calculate_position_size completed. Precision: {precision}, Quantity: {rounded_quantity}")
    return rounded_quantity
