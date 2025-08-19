import csv
import os
from datetime import datetime, timezone

DEFAULT_LOG_FILE_PATH = 'data/trade_log.csv'
HEADER = [
    'timestamp', 'decision', 'outcome', 'signal_narrative',
    'signal_technical', 'signal_sentiment', 'signal_derivatives', 'signal_microstructure'
]

def record_trade(decision: str, outcome: str, signals: list, filepath: str = DEFAULT_LOG_FILE_PATH):
    """
    Records a trade decision and its outcome to a CSV file.

    :param decision: The final trade decision (e.g., 'EXECUTE_LONG').
    :param outcome: The simulated outcome of the trade ('WIN' or 'LOSS').
    :param signals: The list of signals from all layers.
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
            row = [timestamp, decision, outcome] + signals
            writer.writerow(row)

    except IOError as e:
        print(f"Error writing to trade log: {e}")
