# TIBURÓN-01: Autonomous Market Analysis & Trading Engine

## Description

**TIBURÓN-01** is a sophisticated, multi-layered market analysis engine designed to operate based on a ruthless, data-driven protocol. Its purpose is the systematic extraction of capital by identifying and exploiting market inefficiencies and emotional vulnerabilities. This is the final, most advanced version of the prototype.

## Architecture: The Senses of the Predator

The analytical core of TIBURÓN-01 processes the market through six distinct, configurable "senses." A final trading decision is made by a weighted scoring system that synthesizes the signals from all layers.

- **Layer 1: Narrative Analysis:** Identifies dominant market narratives (e.g., 'AI', 'RWA') by measuring their prominence in news media (via **NewsAPI**).
- **Layer 2: Technical Analysis:** Uses a confluence of indicators from the `pandas-ta` library (SMA-50 for trend, RSI-14 for momentum, Bollinger Bands for volatility) to generate a robust signal.
- **Layer 3: Microstructure Analysis (Liquidity Hunting):** Analyzes the depth of the order book (from **Kraken API**) to identify significant liquidity walls that act as support or resistance, generating signals as the price approaches these levels.
- **Layer 4: Derivatives Analysis (Avizor Protocol):** Fetches Open Interest and Funding Rates (from **Bybit API**) and combines them with price action to detect over-leveraged conditions ripe for a squeeze or dump.
- **Layer 5: Sentiment Analysis (The Pulse of the Crowd):** Calculates a blended, weighted sentiment score from two sources: the slower, more reflective sentiment of news headlines (**NewsAPI**) and the faster, more emotional pulse of social media (**Twitter/X API**).
- **Layer 6: On-Chain Analysis (Exchange Flow):** Fetches daily BTC exchange netflow data (from **CryptoQuant API**) and analyzes it for significant anomalies, detecting when large amounts of BTC are moving to or from exchanges.

### The Adaptive Learning Loop
The engine features a closed-loop learning system that allows it to improve its own performance over time by adjusting the weights of the analytical layers based on their historical win rates.

## Installation & Configuration

1.  **Clone the repository and enter it.**
2.  **Create and activate a virtual environment** (`python3 -m venv venv`, `source venv/bin/activate`).
3.  **Install dependencies:** `pip install -r requirements.txt`.
4.  **Set up Environment Variables:** Copy the example file `cp .env.example .env` and open it in a text editor. Add your API keys.

    ```dotenv
    # .env file

    # For NewsAPI (Narrative and News Sentiment)
    NEWS_API_KEY="your_news_api_key_here"

    # For Twitter/X API (Real-time Sentiment)
    TWITTER_BEARER_TOKEN="your_bearer_token_here"

    # For placing real trades on the MEXC exchange
    MEXC_API_KEY="your_mexc_api_key_here"
    MEXC_API_SECRET="your_mexc_api_secret_here"
    ```

5.  **Review `config.json`:** This file controls the bot's core behavior.

    ```json
    {
        "target_pair": "XBTUSD",
        "paper_trading_mode": true,
        "cycle_interval_seconds": 3600,
        "confluence_threshold": 0.7,
        "learning_rate": 0.05,
        "weights": {
            "narrative": 1.0, "technical": 1.0, "sentiment": 1.0,
            "derivatives": 1.0, "microstructure": 1.0, "onchain": 1.0
        }
    }
    ```
    - **`target_pair`**: The Kraken asset pair to trade (e.g., `XBTUSD`, `ETHUSD`).
    - **`paper_trading_mode`**: If `true`, the bot runs but does not execute real trades.
    - **`cycle_interval_seconds`**: Seconds the bot sleeps between each analysis cycle.
    - **`confluence_threshold`**: The normalized score required to trigger a trade.
    - **`learning_rate`**: Controls how quickly the bot adjusts weights.
    - **`weights`**: The importance of each sense. Adjusted automatically by the learning loop.

## Usage

To run the bot as a continuous service, execute the main script from the project's root directory:

```bash
python3 -m src.main
```
To stop it, press `Ctrl+C`.
