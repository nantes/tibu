import san
import pandas as pd
from datetime import datetime, timedelta
import os

# Ensure the data directory exists
if not os.path.exists('shark_tank/data'):
    os.makedirs('shark_tank/data')

# Set the slug and time range
slug = "bitcoin"
end_date = datetime.now()
start_date = end_date - timedelta(days=2*365)

# Fetch data from Santiment
data = san.get(
    f"ohlcv/{slug}",
    from_date=start_date.strftime('%Y-%m-%d'),
    to_date=end_date.strftime('%Y-%m-%d'),
    interval="1d"
)

import sqlite3

# --- Save to CSV ---
csv_output_path = f"shark_tank/data/{slug}_2y.csv"
data.to_csv(csv_output_path)
print(f"Data saved to {csv_output_path}")

# --- Save to SQLite Database ---
# The database will be created in the project's root directory.
db_output_path = "tiburon_lair.db"
conn = sqlite3.connect(db_output_path)

# Rename columns for the database to be more standard SQL
db_data = data.copy()
db_data.rename(columns={
    'openPriceUsd': 'open',
    'highPriceUsd': 'high',
    'lowPriceUsd': 'low',
    'closePriceUsd': 'close',
    'volume': 'volume'
}, inplace=True)

# Write the data to a table named 'bitcoin_prices'
# The index is automatically handled as a column named 'datetime' by to_sql
db_data.to_sql('bitcoin_prices', conn, if_exists='replace', index=True)

conn.close()
print(f"Data also saved to SQLite database: {db_output_path}")
