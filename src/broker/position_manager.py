import pandas as pd
from ..trade_recorder.recorder import DEFAULT_LOG_FILE_PATH
from .mexc_client import place_order
from ..config.manager import is_paper_trading_mode

# Define simple Take Profit / Stop Loss rules
TP_PERCENT = 5.0  # 5% take profit
SL_PERCENT = -2.0 # 2% stop loss

def check_and_update_trades(current_price: float, filepath: str = DEFAULT_LOG_FILE_PATH):
    """
    Checks pending trades, determines their outcome based on TP/SL rules,
    and updates the log file.

    :param current_price: The current market price of the asset being traded.
    :param filepath: The path to the trade log CSV file.
    """
    try:
        df = pd.read_csv(filepath)
    except FileNotFoundError:
        print("Trade log not found. No positions to manage.")
        return

    if 'outcome' not in df.columns or 'entry_price' not in df.columns:
        print("Trade log is malformed. Missing 'outcome' or 'entry_price' column.")
        return

    pending_trades = df[df['outcome'] == 'PENDING'].copy()
    if pending_trades.empty:
        print("No pending trades to update.")
        return

    print(f"Checking {len(pending_trades)} pending trade(s) against current price: {current_price}...")

    outcomes_updated = False
    for index, trade in pending_trades.iterrows():
        entry_price = trade['entry_price']
        decision = trade['decision']

        if entry_price == 0: continue # Skip if entry price is invalid

        # Calculate Profit/Loss percentage
        pnl_percent = ((current_price - entry_price) / entry_price) * 100

        outcome = 'PENDING'
        if decision == 'EXECUTE_LONG':
            if pnl_percent >= TP_PERCENT:
                outcome = 'WIN'
            elif pnl_percent <= SL_PERCENT:
                outcome = 'LOSS'
        elif decision == 'EXECUTE_SHORT':
            # For shorts, the P&L is inverted
            if -pnl_percent >= TP_PERCENT:
                outcome = 'WIN'
            elif -pnl_percent <= SL_PERCENT:
                outcome = 'LOSS'

        if outcome != 'PENDING':
            print(f"Outcome determined for trade at index {index}: {outcome}. Attempting to close position...")
            # Determine the side for the closing order
            closing_side = 'SELL' if decision == 'EXECUTE_LONG' else 'BUY'
            quantity_to_close = trade['quantity']
            symbol_to_close = 'BTCUSDT' # Assuming a single symbol for now

            if is_paper_trading_mode():
                print(f"PAPER TRADING MODE: Would place closing {closing_side} order.")
                # In paper mode, we assume the close is successful and update the log
                df.loc[index, 'outcome'] = outcome
                outcomes_updated = True
            else:
                # Place the closing order
                closing_order_result = place_order(
                    symbol=symbol_to_close,
                    side=closing_side,
                    order_type='MARKET',
                    quantity=quantity_to_close
                )
                # Only update the log if the closing order was placed successfully
                if closing_order_result and not closing_order_result.get('error'):
                    print(f"Successfully placed closing order. Updating log to '{outcome}'.")
                    df.loc[index, 'outcome'] = outcome
                    outcomes_updated = True
                else:
                    print(f"Failed to place closing order for trade at index {index}. Log not updated.")

    if outcomes_updated:
        # Overwrite the CSV with the updated data
        df.to_csv(filepath, index=False)
        print("Trade log updated.")
