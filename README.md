# TIBURÓN-01: Market Analysis & Execution Engine

## Description

**TIBURÓN-01** is a sophisticated, multi-layered market analysis engine designed to operate based on a ruthless, data-driven protocol. Its sole purpose is the extraction of capital by identifying and exploiting market inefficiencies and emotional vulnerabilities.

The system operates on the philosophy that the market is an ecosystem of capital transfer, where profit flows from the emotional and slow to the logical and fast. This engine is designed to be the apex predator in this environment.

## Architecture

The analytical core of TIBURÓN-01 processes the market through five distinct layers. A final trading decision is made only when a **confluence** of signals (a minimum of 3 layers agreeing) is detected.

- **Layer 1: Narrative Analysis:** Identifies dominant market narratives (e.g., AI, RWA) by measuring their prominence in news media.
- **Layer 2: Technical Analysis:** Uses basic technical indicators like Simple Moving Averages (SMA) to determine price trends.
- **Layer 3: Microstructure Analysis (Simplified):** Takes a snapshot of the order book to detect significant liquidity walls that may act as short-term support or resistance.
- **Layer 4: Derivatives Analysis:** Analyzes Open Interest and Funding Rates to gauge leverage in the market and identify potentially crowded trades.
- **Layer 5: Sentiment Analysis:** Uses a contrarian strategy, analyzing news sentiment to detect moments of "Extreme Fear" (a buy signal) or "Extreme Greed" (a sell signal).

The system also includes an **Adaptive Learning Loop**:
1.  **Logging:** All executed trades are logged to `data/trade_log.csv` with a `PENDING` status.
2.  **Position Management:** On each run, the system checks pending trades against a simple Take Profit / Stop Loss rule and updates their status to `WIN` or `LOSS`.
3.  **Performance Analysis:** The system analyzes the historical performance to calculate the win rate for each analytical layer.
4.  **Weight Adjustment:** Based on the performance analysis, the system automatically adjusts the influence (weight) of each layer in the `config.json` file, becoming smarter over time.

## Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository_url>
    cd <repository_directory>
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure API Keys:**
    This project requires an API key from [NewsAPI](https://newsapi.org) for the Sentiment and Narrative analysis layers.

    Set the API key as an environment variable:
    ```bash
    export NEWS_API_KEY='your_news_api_key_here'
    ```

    To enable real order execution, you must also configure your MEXC API keys:
    ```bash
    export MEXC_API_KEY='your_mexc_api_key_here'
    export MEXC_API_SECRET='your_mexc_api_secret_here'
    ```
    **Warning: If these keys are set, the application will attempt to place real orders on the MEXC exchange.**

    *Note: The Binance API calls for derivatives and microstructure data are currently subject to geo-restrictions and may not work in all locations.*

5.  **Configuration File:**
    The project uses a `config.json` file to manage the weights for each analysis layer. The system will automatically adjust these weights over time based on performance. You can reset them to their defaults by replacing the file's content with:
    ```json
    {
        "signal_narrative": 1.0,
        "signal_technical": 1.0,
        "signal_sentiment": 1.0,
        "signal_derivatives": 1.0,
        "signal_microstructure": 1.0
    }
    ```

## Usage

To run the full, multi-layer analysis and receive a final trading decision, execute the main script from the project's root directory:

```bash
python3 -m src.main
```

The script will output the analysis and signal from each layer, followed by a final decision from the execution engine (`EXECUTE_LONG`, `EXECUTE_SHORT`, or `HOLD`) and a historical performance report.
