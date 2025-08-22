import san
import pandas as pd
from datetime import datetime, timedelta
import os

# Ensure the data directory exists
if not os.path.exists('backtesting/data'):
    os.makedirs('backtesting/data')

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

# Save to CSV
output_path = f"backtesting/data/{slug}_2y.csv"
data.to_csv(output_path)

print(f"Data saved to {output_path}")
