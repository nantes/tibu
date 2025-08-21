# TIBURÓN-01: Autonomous Market Analysis & Trading Engine

## Description

**TIBURÓN-01** is a sophisticated, multi-layered market analysis engine designed to operate based on a ruthless, data-driven protocol. Its purpose is the systematic extraction of capital by identifying and exploiting market inefficiencies and emotional vulnerabilities.

The system operates on the philosophy that the market is an ecosystem of capital transfer, where profit flows from the emotional and slow to the logical and fast. This engine is designed to be an apex predator in this environment.

## Architecture

The analytical core of TIBURÓN-01 processes the market through five distinct, configurable "senses." A final trading decision is made by a weighted scoring system that synthesizes the signals from all layers.

- **Layer 1: Narrative Analysis:** Identifies dominant market narratives (e.g., 'AI', 'RWA') by measuring their prominence in news media.
- **Layer 2: Technical Analysis:** Fetches historical price data to calculate Simple Moving Averages (SMA) and determine price trends.
- **Layer 3: Microstructure Analysis:** Analyzes real-time bid-ask spreads from major exchanges to gauge market liquidity.
- **Layer 4: Derivatives Analysis (Proxy):** Uses 24-hour trading volume as a proxy to gauge overall market interest and momentum.
- **Layer 5: Sentiment Analysis:** Employs a contrarian strategy by analyzing news sentiment to detect moments of "Extreme Fear" (a potential buy signal) or "Extreme Greed" (a potential sell signal).

All market data for Layers 2, 3, and 4 is sourced from the public **Kraken REST API**. Sentiment and Narrative data is sourced from **NewsAPI**.

### The Adaptive Learning Loop
The engine features a closed-loop learning system that allows it to improve its own performance over time by adjusting the weights of the analytical layers based on their historical win rates.

## Installation & Configuration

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

4.  **Set up Environment Variables:**
    The application uses a `.env` file to manage API keys.

    -   Copy the example file: `cp .env.example .env`
    -   Open the new `.env` file in a text editor.
    -   Add your API keys for the services you intend to use.

    ```dotenv
    # .env file

    # Required for Narrative and Sentiment Analysis from https://newsapi.org
    NEWS_API_KEY="your_news_api_key_here"

    # Required for placing real trades on the MEXC exchange
    MEXC_API_KEY="your_mexc_api_key_here"
    MEXC_API_SECRET="your_mexc_api_secret_here"
    ```

5.  **Review `config.json`:**
    This file controls the bot's core behavior.

    ```json
    {
        "target_pair": "XBTUSD",
        "paper_trading_mode": true,
        "cycle_interval_seconds": 3600,
        "confluence_threshold": 0.7,
        "learning_rate": 0.05,
        "weights": {
            "narrative": 1.0,
            "technical": 1.0,
            "sentiment": 1.0,
            "derivatives": 1.0,
            "microstructure": 1.0
        }
    }
    ```
    - **`target_pair`**: The Kraken asset pair to trade (e.g., `XBTUSD`, `ETHUSD`).
    - **`paper_trading_mode`**: **Crucial safety feature.** If `true`, the bot runs but does not execute real trades. If `false`, it places real orders on MEXC.
    - **`cycle_interval_seconds`**: The number of seconds the bot will "sleep" between each full analysis cycle.
    - **`confluence_threshold`**: The normalized score (from -1.0 to 1.0) that the analysis engine must reach to trigger a LONG or SHORT signal. A value of `0.7` requires a strong consensus among the layers.
    - **`learning_rate`**: Controls how quickly the bot adjusts its `weights` based on performance.
    - **`weights`**: The current importance of each analysis layer. These are adjusted automatically by the learning loop.

## Usage

To run the bot as a continuous service, execute the main script from the project's root directory:

```bash
python3 -m src.main
```

The bot will print its analysis and decisions to the console for each cycle. To stop it, press `Ctrl+C`.
