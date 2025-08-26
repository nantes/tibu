# TIBURÓN-01: Singular Intelligence Trading Engine

## Description

**TIBURÓN-01** is the result of the "Singularity Protocol," a complete architectural refactoring to create a faster, simpler, and more robust trading engine. It operates on a unified data source, reducing latency and complexity while maintaining its lethal, data-driven purpose.

## Architecture: The Singular Vision

The engine's analytical core has been streamlined. All market intelligence—on-chain, social, and financial—is now sourced from a single, unified provider: **Santiment**. This is achieved via the `sanpy` library and a single, efficient GraphQL query per analysis cycle.

The bot now processes the market through four refined "senses":

- **Technical Analysis:** Uses a confluence of indicators from the `pandas-ta` library (SMA-50, RSI-14, Bollinger Bands) on Santiment's OHLCV data.
- **Derivatives Analysis:** Implements the "Avizor Protocol" by analyzing Santiment's `open_interest` and `funding_rates_aggregated` metrics combined with price action.
- **Sentiment Analysis:** Gauges the pulse of the crowd by analyzing Santiment's `social_volume_total` and `sentiment_balance_total` metrics, which provide a pre-processed measure of market emotion.
- **On-Chain Analysis:** Detects significant market movements by analyzing Santiment's `exchange_inflow` and `exchange_outflow` data to find anomalies.
- **Eco del Depredador (Internal Sense):** TIBURÓN-01's first internal sense. Instead of observing the market, it observes *itself*. Every trade decision is recorded as a "signature" in its memory (`tiburon_lair.db`). When analyzing a new opportunity, the Echo sense compares the current market signals to all past signatures. If the current situation strongly resembles past victories, it provides a positive signal. If it resembles past failures, it provides a negative or cautionary signal. This allows the predator to learn from its own unique combat history, making it more adaptive and resource-efficient, as this sense requires zero external API calls.

### The Adaptive Learning Loop
The engine retains its closed-loop learning system, allowing it to improve its own performance over time by adjusting the weights of its analytical layers—including the new Echo sense—based on their historical win rates.

## Installation & Configuration

1.  **Clone the repository and enter it.**
2.  **Create and activate a virtual environment** (`python3 -m venv venv`, `source venv/bin/activate`).
3.  **Install dependencies:** `pip install -r requirements.txt`.
4.  **Set up Environment Variables:** Copy the example file `cp .env.example .env` and open it in a text editor. Add your API keys.

    ```dotenv
    # .env file

    # Required for fetching all market data from Santiment (https://santiment.net/)
    SANTIMENT_API_KEY="your_santiment_api_key_here"

    # Required for placing real trades on the MEXC exchange
    MEXC_API_KEY="your_mexc_api_key_here"
    MEXC_API_SECRET="your_mexc_api_secret_here"
    ```

5.  **Review `config.json`:** This file controls the bot's core behavior.

    ```json
    {
        "target_slug": "bitcoin",
        "paper_trading_mode": true,
        "cycle_interval_seconds": 3600,
        "confluence_threshold": 0.7,
        "learning_rate": 0.05,
        "weights": {
            "technical": 1.0,
            "sentiment": 1.0,
            "derivatives": 1.0,
            "onchain": 1.0
        }
    }
    ```
    - **`target_slug`**: The Santiment asset slug to trade (e.g., `bitcoin`, `ethereum`).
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
