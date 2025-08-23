import csv
import os
from datetime import datetime, timezone

DEFAULT_LOG_FILE_PATH = 'data/trade_log.csv'
HEADER = [
    'timestamp', 'decision', 'outcome', 'entry_price', 'quantity', 'market_regime',
    'technical', 'sentiment', 'derivatives', 'onchain', 'volatility'
]

def record_trade(decision: str, outcome: str, entry_price: float, quantity: float, signals: list, market_regime: str, filepath: str = DEFAULT_LOG_FILE_PATH):
    """
    Records a trade decision and its outcome to a CSV file.

    :param decision: The final trade decision (e.g., 'LONG', 'SHORT').
    :param outcome: The outcome of the trade ('PENDING', 'WIN', 'LOSS').
    :param entry_price: The price at which the trade was entered.
    :param quantity: The quantity of the asset traded.
    :param signals: The list of signals from all layers.
    :param market_regime: The detected market regime at the time of the trade.
    :param filepath: The path to the log file. Defaults to the production path.
    """
    # Ensure the data directory exists
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    file_exists = os.path.isfile(filepath)

    try:
        with open(filepath, 'a', newline='') as csvfile:
            writer = csv.writer(csvfile)

            if not file_exists:
                writer.writerow(HEADER)

            # Use timezone-aware UTC datetime
            timestamp = datetime.now(timezone.utc).isoformat()
            row = [timestamp, decision, outcome, entry_price, quantity, market_regime] + signals
            writer.writerow(row)

    except IOError as e:
        print(f"Error writing to trade log: {e}")
