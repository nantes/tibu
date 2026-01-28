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
- **Dynamic Risk Protocol (ATR):** TIBURÓN-01 now employs an advanced volatility-adjusted risk management system. Instead of static percentages, Stop Loss and Take Profit levels are dynamically calculated using the Average True Range (ATR), ensuring the bot tightens or widens its defensive parameters based on the current market turbulence.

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

## Anatomía de la Configuración (`config.json`)

Este archivo es el cerebro externo de TIBURÓN-01, permitiendo al Guardián controlar cada faceta de su comportamiento sin necesidad de cirugía de código.

### Configuración General
-   `"database_path"`: `string` - Ruta al archivo de la base de datos SQLite donde la cría almacena su memoria de operaciones.
-   `"target_slug"`: `string` - El identificador del activo a cazar, usado por varias APIs (ej. "bitcoin").
-   `"target_cashtag"`: `string` - El "cashtag" del activo para APIs sociales (ej. "$BTC").
-   `"paper_trading_mode"`: `boolean` - Si es `true`, el bot ejecutará toda su lógica pero no enviará órdenes reales al broker.
-   `"mexc_recv_window"`: `integer` - Ventana de tiempo (en milisegundos) para la validez de las peticiones a la API de MEXC.

### Ciclo de Caza
-   `"full_cycle_interval_seconds"`: `integer` - Segundos que la cría duerme entre ciclos de caza completos.
-   `"light_cycle_enabled"`: `boolean` - Si es `true`, la cría ejecutará ciclos de percepción ligeros (solo precio) entre los ciclos completos.
-   `"light_cycles_per_full_cycle"`: `integer` - El número de ciclos ligeros a ejecutar por cada ciclo completo.
-   `"light_cycle_interval_seconds"`: `integer` - Segundos que la cría duerme entre ciclos ligeros.

### Gestión de Riesgo y Estrategia
-   `"risk_per_trade_pct"`: `float` - El porcentaje del balance total a arriesgar en cada operación. Usado para calcular el tamaño de la posición.
-   `"stop_loss_pct"`: `float` - Porcentaje por debajo (para LONGs) or por encima (para SHORTs) del precio de entrada donde se debe colocar el Stop Loss.
-   `"take_profit_pct"`: `float` - Porcentaje por encima (para LONGs) or por debajo (para SHORTs) del precio de entrada donde se debe colocar el Take Profit.
-   `"fng_aggression_factor"`: `float` - Factor que modula el umbral de confluencia basado en el Índice de Miedo y Codicia. Un valor de `0.1` significa un ajuste del 10%.
-   `"strategy"`: `object` - Define la estrategia de caza a utilizar.
    -   `"name"`: `string` - El nombre de la clase de la estrategia (ej. "ConfluenceStrategy").
    -   `"params"`: `object` - Parámetros específicos para la estrategia, como `"confluence_threshold"`.
-   `"weights"`: `object` - Define los pesos de cada sentido para el cálculo de la señal de la estrategia, separados por régimen de mercado (`Uptrend`, `Downtrend`, `Sideways`).

### Mapeo de Símbolos
-   `"asset_mapping"`: `object` - Un diccionario para traducir el `target_slug` a los diferentes formatos de símbolo requeridos por cada API.

### Sistema Sensorial: Sentimiento
-   `"sentiment"`: `object` - El panel de control para el cerebro de fusión de sentimiento.
    -   `"sources"`: `list[string]` - Lista de los sentidos a activar (ej. `["newsapi", "stocktwits"]`).
    -   `"fusion_weights"`: `object` - Diccionario que asigna un peso a cada fuente para el cálculo del `fused_score`.
    -   `"frenzy_threshold"`: `float` - Número de desviaciones estándar que el `fused_score` debe superar para activar el "modo frenesí".
    -   `"frenzy_multiplier"`: `float` - Factor por el cual se multiplica el peso del sentimiento durante el modo frenesí.
    -   `"baseline_window"`: `integer` - El número de puntos de datos históricos a usar para calcular la media y desviación estándar de la línea de base del sentimiento.
    -   `"extreme_threshold"`: `float` - El umbral (de -1 a 1) que el `fused_score` debe cruzar para generar una señal contraria de COMPRA/VENTA.
    -   `"newsapi"`: `object` - Configuración para el fetcher de NewsAPI.
    -   `"stocktwits"`: `object` - Configuración para el fetcher de Stocktwits.

### Otros Parámetros
-   `"learning_rate"`: `float` - Tasa de aprendizaje para el optimizador de pesos.
-   `"echo_similarity_threshold"`: `float` - Umbral de similitud de coseno para el sentido del "Eco del Depredador".
-   `"ecosystem"`: `object` - Parámetros para el análisis de correlación del ecosistema.
-   `"volatility_min_threshold_pct"` / `"volatility_max_threshold_pct"`: `float` - Umbrales de volatilidad (ATR normalizado) para el filtro de caza.
-   `"long_term_sma_period"` / `"threshold_pct"`: `integer`, `float` - Parámetros para el detector de régimen de mercado.
-   `"optimized_parameters"`: `object` - Parámetros de indicadores técnicos optimizados por régimen.

## Usage

To run the bot as a continuous service, execute the main script from the project's root directory:

```bash
python3 -m src.main
```
To stop it, press `Ctrl+C`.
