# TIBURÓN-01: Agent Intelligence & System Architecture

This document provides a comprehensive, step-by-step technical blueprint of TIBURÓN-01. It is designed for AI agents and developers to understand the system's inner workings, biological metaphors, and operational flow without needing to read the entire codebase.

---

## 1. System Overview

TIBURÓN-01 is a data-driven, autonomous trading predator. Its architecture is built around the "Singularity Protocol," which centralizes market intelligence to reduce latency and maximize confluence. It uses a modular "sense" system to perceive the market, an internal "echo" memory to learn from past experiences, and a strategic "cortex" to execute trades.

**Core Mission:** Profitable asset hunting through extreme confluence and risk management.

---

## 2. Architecture & Data Flow

### 2.1 Component Diagram (Mermaid)

```mermaid
graph TD
    subgraph External_Oceans [External APIs]
        SN[Santiment - Primary Intel]
        BB[Bybit - Derivatives]
        MX[MEXC - Execution]
        NA[NewsAPI - Hearing]
        ST[Stocktwits - Pulse]
        FG[Fear & Greed Index]
    end

    subgraph Nervous_System [Core Engine]
        MB[TiburonBot - Main Loop]
        CM[ConfigManager]
        DM[DatabaseManager - SQLite]
        EA[EchoAnalyzer - FAISS Vector Memory]
    end

    subgraph Sensory_Cortex [Signal Generation]
        TS[Technical Sense - pandas-ta]
        DS[Derivatives Sense - Funding/OI]
        SS[Sentiment Sense - Fused Hearing]
        OS[On-chain Sense - Inflows/Outflows]
        MS[Microstructure - Abyssal Vision]
        ES[Ecosystem Sense - Correlations]
        VS[Vision Sense - Pattern Recognition]
        LS[LLM Sense - Cerebro Profundo]
    end

    subgraph Strategic_Cortex [Decision Making]
        RD[Regime Detector - SMA Filter]
        CS[Confluence Strategy - Weighted Fusion]
        PS[Position Sizer - Risk Management]
    end

    subgraph Motor_System [Execution]
        BR[Broker Interface]
        SB[SimulationBroker - Phantom Mode]
        MBR[MexcBroker - Apex Mode]
    end

    %% Flow
    SN --> MB
    BB --> MB
    NA --> SS
    ST --> SS
    SS --> CS
    MB --> RD
    RD --> CS
    MB --> Sensory_Cortex
    Sensory_Cortex --> CS
    CS --> MB
    MB --> PS
    PS --> BR
    BR --> MX
    BR --> SB
    MB --> EA
    EA <--> DM
    MB --> DM
```

---

## 3. Step-by-Step Operational Flow (APB - Idiot Proof)

### Phase 1: Awakening (Initialization)
1.  **Environment Loading:** The bot loads `.env` for API keys and `config.json` for hunting parameters.
2.  **Organ Setup:**
    *   **ConfigManager:** Validates all settings.
    *   **DatabaseManager:** Opens `tiburon_lair.db` and ensures tables exist.
    *   **SentimentAnalyzer:** Loads historical sentiment baseline from `data/sentiment_analyzer.pkl`.
    *   **EchoAnalyzer:** Queries all past trades from the DB, vectorizes their market signatures, and builds a **FAISS index** for instant retrieval.
    *   **Broker Selection:** Chooses between `SimulationBroker` (Phantom Mode), `MexcBroker` (Apex Mode), or None (Shadow/Paper Mode).

### Phase 2: The Hunting Loop
The bot operates in two cycles:
*   **Light Cycle:** Every few minutes, it fetches ONLY the latest price to keep the `MarketDataContext` warm.
*   **Full Cycle:** The actual hunt. Executes the complete analysis pipeline.

### Phase 3: The Full Analysis Pipeline
1.  **Data Gathering:**
    *   Fetches OHLCV, On-chain, and Social metrics from Santiment.
    *   Fetches Funding Rates and Open Interest from Bybit.
    *   Fetches Real-time News and Stocktwits sentiment.
2.  **Context Creation:** Wraps raw data into `MarketDataContext` for indicator calculation.
3.  **Regime Detection:** Checks if price is above/below the 200 SMA (plus/minus a threshold).
    *   Regimes: `Uptrend`, `Downtrend`, `Sideways`.
    *   Each regime uses different **Weight Sets** for the signals.
4.  **Signal Generation:** Each "sense" produces a value between -1 (Bearish) and 1 (Bullish).
5.  **Strategy Confluence (The Brain):**
    *   **Volatility Filter:** If market is too dead or too chaotic (ATR thresholds), it aborts (NEUTRAL).
    *   **Abyssal Vision Override:** If a massive liquidity wall is detected in the Order Book, it ignores everything else and follows the wall.
    *   **Echo Check:** Compares current signals against the FAISS memory. If current context looks like a past WIN, `echo_signal` = 1.
    *   **Sentiment Frenzy:** If social noise is > X standard deviations from baseline, it amplifies the Sentiment Weight (Contrarian move).
    *   **Score Calculation:** `Normalized Score = Σ (Signal * Weight) / Σ Weights`.
    *   **Ecosystem Veto:** If the asset is diverging too much from its "pack" (e.g., BTC vs ETH/SOL), the score is penalized.
    *   **F&G Adjustment:** If the Fear & Greed index is at extremes, it tightens or relaxes the threshold for entry.

### Phase 4: The Strike (Execution)
1.  **Decision:** If `Normalized Score` > `Threshold`, decision = LONG. If < `-Threshold`, decision = SHORT.
2.  **Position Sizing:** Calculates how many units to buy based on:
    *   Account Balance.
    *   Risk per trade % (e.g., 1%).
    *   Distance to Stop Loss.
3.  **Minimum Bite Check:** If the trade value is < 1 USDT, the attack is aborted (waste of energy).
4.  **Broker Call:** Sends the Market Order + Stop Loss + Take Profit to the exchange.

### Phase 5: Digestion (Post-Trade)
1.  **Record Trade:** Saves the "Signature" (all signals + entry price) to the DB as `PENDING`.
2.  **Monitor:** The `PositionManager` tracks open trades to see if they hit TP/SL.
3.  **Optimize:** Periodically analyzes win rates to slightly adjust signal weights.

---

## 4. The Senses (Detailed Logic)

### 4.1 Technical Sense (`technical`)
Uses `pandas-ta` to calculate:
*   **SMA:** Price relative to average.
*   **RSI:** Momentum (Oversold < 30, Overbought > 70).
*   **Bollinger Bands:** Volatility/Reversion (Price touching bands).
*   **Confluence:** Requires at least `N` technical indicators to agree to produce a 1 or -1 signal.

### 4.2 Echo Sense (`echo`) - *Internal Memory*
1.  **Vectorization:** Every trade is stored as a vector: `[tech, sent, deriv, onchain, vol]`.
2.  **Search:** Uses **FAISS IndexFlatIP** (Inner Product) on L2-normalized vectors to calculate **Cosine Similarity**.
3.  **Logic:** If the current market vector is > 80% similar to past winning vectors, it generates a `+1`.

### 4.3 Sentiment Sense (`sentiment`) - *Modular Hearing*
1.  **Fission:** Collects scores from NewsAPI and Stocktwits.
2.  **Fusion:** Weighted average of sources.
3.  **Baseline:** Calculates Mean and StdDev of the last 200 points.
4.  **Frenzy Mode:** If `abs(current - mean) > frenzy_threshold * std`, it triggers a frenzy state that changes strategy weights.

### 4.4 Microstructure (`microstructure`) - *Abyssal Vision*
1.  **Depth Scan:** Downloads the order book.
2.  **Wall Detection:** Finds price levels where volume is > 95th percentile of the book.
3.  **Proximity:** If price is within 5% of a "Wall", it generates a signal. Closest wall wins.

### 4.5 Vision Sense (`vision`) - *Visión del Depredador*
1.  **Geometric Analysis:** Analyzes peaks and valleys in price action.
2.  **Pattern Recognition:** Detects complex structures like Head & Shoulders, Double Tops/Bottoms, and Triangles.
3.  **Logic:** Simulates computer vision by identifying shapes that indicate trend exhaustion or continuation.

### 4.6 LLM Sense (`llm`) - *Cerebro Profundo*
1.  **Context Assembly:** Gathers all market signals, regime info, and news into a high-level prompt.
2.  **Reasoning:** Uses a local LLM (Ollama) to perform cross-layer analysis and identify hidden risks.
3.  **Decision:** Returns a reasoning-backed decision (LONG/SHORT/NEUTRAL) with a confidence score.

---

## 5. Hardware & LLM Recommendations

For optimal performance of the `LLM Sense` ("Cerebro Profundo") using Ollama, select the model that best fits your hardware constraints.

### 5.1 Scenario A: Nvidia RTX 2070 Super (8GB VRAM) + 32GB System RAM
*   **Bottleneck:** 8GB VRAM is the limit for fast, GPU-only inference.
*   **Recommended Model:** `qwen2.5:7b` or `llama3.1:8b` (Quantized).
    *   *Performance:* Extremely fast and efficient. `qwen2.5:7b` is particularly strong in reasoning benchmarks for its size.
*   **Alternative (Slower but Smarter):** `mistral-nemo:12b` (might require partial offloading to RAM).
    *   *Note:* Avoid models >14B parameters unless you accept slow CPU offloading.

### 5.2 Scenario B: Mac Pro / MacBook Pro (M-Series) with 20GB+ Unified Memory
*   **Advantage:** Unified Memory allows the GPU to access a larger pool of RAM.
*   **Recommended Model:** `qwen2.5:14b`.
    *   *Performance:* excellent balance of speed and intelligence. Fits comfortably in 20GB RAM.
*   **Power User Choice:** `qwen2.5:32b` (requires ~20GB VRAM, ideal for 24GB+ systems).
    *   *Note:* Qwen 2.5 32B rivals GPT-4 in many coding/reasoning tasks and is the "Apex Predator" choice if hardware permits.

### 5.3 Quick Setup (Ollama)
```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull the recommended model
ollama pull llama3
```

---

## 6. Operation Modes

| Mode | `paper_trading_mode` | `simulation_mode` | Description |
| :--- | :--- | :--- | :--- |
| **Shadow** | `true` | `any` | Observer only. Logs decisions but executes nothing. |
| **Phantom** | `false` | `true` | Operates on `data/simulated_wallet.json`. Real logic, fake money. |
| **Apex** | `false` | `false` | Operates on MEXC with real API keys and real capital. |

---

## 7. Installation & Execution (APB)

1.  **Setup Environment:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    ```
2.  **Configuration:**
    *   Rename `.env.example` to `.env` and fill in `SANTIMENT_API_KEY` and `MEXC_API_KEY`.
    *   Edit `config.json` to set your `target_slug` (e.g., "bitcoin").
3.  **Launch:**
    ```bash
    python3 -m src.main
    ```

---

## 8. Technical Debt & Maintenance

### ✅ Recent Fixes (Mantenimiento)
1.  **Strategy Stability Visualization:** Implementada la visualización de la métrica de estabilidad (fitness score) en el Dashboard (`src/dashboard/app.py`). Ahora se puede auditar la robustez de los parámetros optimizados por régimen. `StrategyParameterOptimizer` retorna el score y `MetaAgent` lo persiste en `config.json`.
2.  **Oracle Dashboard Integration:** Integrado el Tiburon Oracle en el Dashboard de Streamlit (`src/dashboard/app.py`). Ahora incluye una interfaz de chat interactiva que permite interrogar al sistema sobre operaciones recientes, estado del mercado y logs de razonamiento LLM.
3.  **Tiburon Oracle (Natural Language Query Interface):** Implementado un módulo de consulta (`src/oracle`) y CLI (`ask_oracle.py`) que permite interrogar al sistema sobre su estado y historial utilizando el motor LLM existente con precisión quirúrgica.
4.  **Command Control via Chat:** Implementada la capacidad de controlar el bot vía comandos de Telegram (`/status`, `/stop`, `/force`, `/ping`) mediante long polling y threading, mejorando la gestión operativa en tiempo real.
2.  **Cerebro Profundo e Instinto Visual:** Se implementaron los nuevos sentidos `vision` (reconocimiento de patrones geométricos) y `llm` (análisis profundo vía Ollama) inspirados en la visión de IA avanzada para trading (Shark Tank).
2.  **Aprendizaje Autónomo Reforzado:** El `optimizer.py` ahora calibra automáticamente 10 capas analíticas y posee un umbral de "supervivencia" más agresivo para descartar señales ruidosas.
3.  **Migración de Base de Datos:** Se añadió lógica de migración automática en `DatabaseManager` para soportar nuevas columnas de señales sin perder datos históricos.
4.  **Broker Interface Mismatch Fixed:** Se añadió el parámetro `price` a `BaseBroker.place_order` y `MexcBroker.place_order` para asegurar compatibilidad con `main.py` y el flujo de ejecución real.
2.  **Sentiment Data Structure Fixed:** `main.py` ahora preserva el diccionario completo de sentimiento. `ConfluenceStrategy` ahora puede detectar correctamente el "Modo Frenesí" (Instinto de Sangre).
3.  **Signal Recording Robustness:** `record_trade` ahora maneja señales complejas (diccionarios), extrayendo el valor numérico correcto para la base de datos.
4.  **Data Directory Persistence:** Se aseguró la creación automática del directorio `data/` antes de operaciones de escritura en `SentimentAnalyzer`.
5.  **⚡ Santiment Fetching Optimized:** Se combinaron las 4 peticiones a Santiment en un solo request GraphQL con alias, reduciendo drásticamente la latencia de red.
6.  **⚡ Indicator Reuse & Light Cycle Boost:** `get_technical_signal` ahora reutiliza indicadores si ya existen en el contexto. El Ciclo Ligero ahora omite el pre-cálculo de indicadores y persiste el precio en la DB.
7.  **Trend Data Correction:** Se incrementó la descarga de OHLCV a 250 días para permitir el funcionamiento real del indicador `SMA_200` para detección de régimen.
8.  **Motor de Backtest Avanzado:** Se ha transformado el backtest en una herramienta de alta fidelidad que simula todas las capas de inteligencia (11 sentidos), incluyendo el aprendizaje autónomo de pesos y el sentido del Eco. Utiliza pre-cálculos vectorizados para procesar años de datos en segundos.
9.  **Gestión de Riesgo Dinámica (ATR):** Se implementó el protocolo de Riesgo Dinámico basado en ATR (Average True Range) para el cálculo automático de Stop Loss y Take Profit, permitiendo que la cría se adapte a la volatilidad del océano en tiempo real.
10. **Refactorización de Precisión:** Se resolvió la deuda técnica en `PositionSizer`, expandiendo el mapa de precisión para múltiples activos y permitiendo la inyección de precisión dinámica.
11. Refinamiento de Sentimiento LLM: Se integró el `LLMAnalyzer` en el `SentimentAnalyzer` para refinar los titulares de NewsAPI, mejorando la calidad del sentimiento social.
12. Resiliencia de API y Reintentos: Se implementó un decorador `retry_with_backoff` centralizado en `src/utils/decorators.py` y se aplicó a todos los fetchers (Santiment, Bybit, NewsAPI, F&G).
13. Control de Frecuencia NewsAPI: Se implementó caché interna y un intervalo de fetch configurable para respetar el límite de 100 peticiones/día del tier gratuito.
14. Evolución de Riesgo Dinámico: Se hizo configurable la longitud del ATR (`atr_length`) y se robusteció el cálculo de SL/TP con fallbacks ante datos inválidos.
15. Backtest Config Awareness: El motor de backtest (`shark_tank/run_backtest.py`) ahora se sincroniza dinámicamente con `ConfigManager` para utilizar los parámetros definidos por el usuario (Longitud ATR, Periodos SMA, Umbrales de Régimen) en lugar de valores hardcoded, asegurando consistencia con el entorno de trading real y el Protocolo de Riesgo Dinámico.
16. **Confluencia Multi-Temporal:** Se implementó `_check_timeframe_alignment` en `ConfluenceStrategy` y se actualizó el ciclo principal para obtener datos de marcos temporales secundarios (ej. 1h/15m) y vetar operaciones si la tendencia secundaria diverge.
17. **VOI (Volume Order Imbalance) Implementado:** Se completó la implementación de `LiquidityAnalyzer` integrando el análisis de flujo de órdenes (VOI). `TiburonBot` ahora persiste el analizador para rastrear cambios en el volumen de ofertas/demandas a lo largo del tiempo, combinando esta señal dinámica con la detección estática de muros de liquidez.
18. **Global Macro Integration:** Se integró `src/data/macro_fetcher.py` (vía `yfinance`) y se actualizó `EcosystemAnalyzer` para correlacionar criptoactivos con SPX y DXY, aplicando lógica de inversión para el dólar (correlación negativa = bullish). Se mejoró la alineación de timestamps entre mercados 24/7 y tradicionales.
19. **Whale Sense Integration (Amplificador):** Se integraron las métricas de `whale_transaction_count_100k_usd` y `1m_usd` desde Santiment. Se modificó `src/data_fetcher.py` para obtenerlas eficientemente y `src/database/manager.py` para persistirlas (con migración automática). `src/signals/onchain.py` ahora implementa un "Amplificador de Ballenas": si la actividad de ballenas es anómala (Z-score > 2.0), se reduce el umbral de señal de flujo neto de 1.5 a 0.8, permitiendo detectar movimientos fuertes antes.
20. **Arquitectura Multi-Activo (Fundación):** Se refactorizó `TiburonBot` (main loop), `ConfigManager`, y la base de datos para soportar múltiples activos simultáneamente. `LiquidityAnalyzer` ahora gestiona estado por activo. `EcosystemAnalyzer` es dinámico. Se añadió la columna `symbol` a `trade_log` para aislar historiales de operaciones.
21. **Sensory Health Check (Garbage In Protection):** Se implementó un protocolo de salud sensorial en `TiburonBot`. Si el porcentaje de sensores activos (Precio, Sentimiento, Derivados, Onchain, Microestructura, F&G) cae por debajo del umbral configurado (`sensory_health_threshold`), la caza se aborta para prevenir operaciones con datos incompletos.
22. **Estabilidad de Entorno:** Se restauraron implementaciones dummy para `mexc_fetcher` y `macro_fetcher` que causaban errores de importación en pruebas, asegurando la integridad del CI/CD.
23. **Santiment Batch Fetching (Performance):** Implementación de `get_batch_metrics` con queries GraphQL combinadas y alias dinámicos para descargar métricas de múltiples activos (chunks de 5) en una sola petición, reduciendo drásticamente la latencia en entornos multi-activo.
24. **Global Circuit Breaker (Systemic Defense):** Implementación de un mecanismo de "Circuit Breaker" en el bucle principal. Si la tasa de fallos de análisis de activos supera el umbral configurado (ej. 30%), el bot aborta el ciclo completo y entra en modo de enfriamiento, protegiendo contra fallos sistémicos de API o datos.
25. **Genetic Algorithm Optimization (Evolutionary Learning):** Se reemplazó la heurística simple de ajuste de pesos en `optimizer.py` por un `GeneticOptimizer` completo. Este módulo utiliza algoritmos genéticos (selección, cruce, mutación) para evolucionar los pesos de la estrategia basándose en el historial de operaciones (`trade_log`), optimizando para maximizar victorias y minimizar pérdidas de manera mucho más efectiva y global.
26. **Performance Monitoring (Scaling):** Se implementó `src/utils/performance_monitor.py` y se integró en el bucle principal. Ahora se monitorean tiempos de ejecución por activo y uso de CPU/Memoria del sistema, permitiendo evaluar la escalabilidad con más de 50 activos.
27. **LLM Sentiment Integration:** Se robusteció la integración con Ollama (Cerebro Profundo) en `src/signals/llm_analysis.py` implementando reintentos (`retry_with_backoff`) y parsing de JSON resistente a bloques Markdown. Se añadieron pruebas unitarias e integración con `SentimentAnalyzer` para refinar el sentimiento de noticias usando modelos locales (ej. Llama 3).
28. **Cleanup of Deprecated Scripts:** Se eliminaron los scripts obsoletos `run_backtest.py` y `optimize.py` del directorio raíz, así como datos de prueba antiguos (`bitcoin_2y.csv`). Se actualizó `.gitignore` para excluir artefactos de scripts de automatización (`.branches_before`, etc.), reduciendo la deuda técnica y la confusión en el desarrollo.
29. **The Satellite Sense (Google Trends):** Se integró `src/signals/satellite.py` utilizando `pytrends`. Este "sentido" monitoriza el interés de búsqueda global (Google Trends) como indicador contrarian (FOMO extremo = Señal Bajista). Se configuró un intervalo de 4 horas para evitar límites de tasa y se integró en el bucle principal y la configuración de pesos.
30. **Real MEXC & Macro Fetchers:** Se implementaron `src/data/mexc_fetcher.py` (vía `requests`) y `src/data/macro_fetcher.py` (vía `yfinance`) con lógica real, eliminando las implementaciones dummy. Incluyen manejo de errores robusto, reintentos (`retry_with_backoff`) y normalización de DataFrames (UTC index). Se añadieron tests unitarios exhaustivos en `tests/data/`.
31. **Whale Alert Integration:** Se integró el sentido `whale_alert` utilizando la API de Whale Alert. Este analizador detecta grandes flujos netos de transacciones hacia/desde exchanges (Inflow = Bearish, Outflow = Bullish). Incluye `WhaleAlertFetcher` con reintentos y configuración de pesos en `config.json`.
32. **Telegram Notifications (Observability):** Se implementó un sistema de notificaciones vía Telegram (`src/notification/telegram_bot.py`). Notifica eventos críticos: Ejecución de operaciones (Real/Paper), activación del Circuit Breaker y Fallos Críticos del sistema. Se utiliza `threading` para enviar mensajes de forma asíncrona (non-blocking) y se reintenta automáticamente en caso de fallo de red.
33. **Discord Notifications (Observability):** Se implementó soporte para notificaciones vía Discord Webhooks (`src/notification/discord_bot.py`). Complementa el sistema de notificaciones permitiendo enviar alertas a canales de Discord. Funciona en paralelo con Telegram y utiliza `threading` para no bloquear el ciclo principal.
34. **Dashboard de Control (Observability):** Se implementó una interfaz web basada en Streamlit (`src/dashboard/app.py`) para visualizar métricas, historial de operaciones, curva de equidad simulada y datos de mercado. Incluye script `run_dashboard.sh` para fácil lanzamiento.
35. **Multi-Model LLM Support (Flexibility):** Se refactorizó `src/signals/llm_analysis.py` implementando el patrón Strategy con `LLMProvider`. Ahora soporta **OpenAI** (GPT-4o, etc.) además de **Ollama** (Llama 3), configurable vía `config.json`. Esto permite usar modelos más potentes en la nube o modelos locales según disponibilidad y preferencia.
36. **Anthropic & Gemini Integration:** Se extendió `src/signals/llm_analysis.py` con `AnthropicProvider` (Claude) y `GeminiProvider` (Google), completando el soporte para las principales IAs generativas. Se añadieron las dependencias correspondientes y pruebas unitarias con mocking.
37. **Google GenAI Migration:** Se migró la integración de Gemini de la librería obsoleta `google.generativeai` a la nueva `google-genai` SDK (v1.0+), eliminando advertencias de deprecación y asegurando compatibilidad futura.
38. **Restoration of Missing Data Fetchers:** Se reimplementaron `src/data/macro_fetcher.py` y `src/data/mexc_fetcher.py` que estaban ausentes a pesar de estar documentados. Se corrigió el `.gitignore` que ignoraba incorrectamente `src/data/` y se añadieron pruebas unitarias en `tests/data/`.
39. **Migrate price_fetcher to MEXC:** `src/data/price_fetcher.py` fue refactorizado para utilizar `src/data/mexc_fetcher.py`, eliminando la dependencia de la API de Binance. Esto consolida la obtención de precios en la plataforma de ejecución (MEXC), garantizando mayor consistencia entre señales y ejecución. Se añadió `get_ticker_price` a `mexc_fetcher` y se actualizaron los tests.
40. **Advanced LLM Reasoning Chains (Agentic Mode):** Se implementó una cadena de razonamiento multi-agente en `LLMAnalyzer`. Ahora soporta un modo "agentic" (configurable en `config.json`) donde tres agentes especializados (Gestor de Riesgo, Analista de Crecimiento y Gestor de Portafolio) debaten secuencialmente para generar una señal final más robusta y fundamentada.
41. **Restoration of Whale Alert Fetcher:** Se reimplementó `src/data/whale_alert_fetcher.py` que estaba ausente a pesar de estar referenciado en `main.py` y `AGENTS.md`. Incluye manejo de API key desde `.env` y lógica de reintentos robusta. Se añadieron tests unitarios en `tests/data/test_whale_alert_fetcher.py` y se actualizó `.env.example`.
42. **Multi-Model Agent Debate:** Implementada la capacidad de asignar proveedores de LLM específicos (OpenAI, Anthropic, Ollama, Gemini) a cada rol de la cadena de razonamiento (Riesgo, Crecimiento, Portafolio) vía `config.json`, permitiendo un debate real entre modelos especializados.
43. **LLM Agent Performance Logging:** Se implementó `llm_analysis_logs` en la base de datos y la lógica de registro en `LLMAnalyzer` y `TiburonBot`. Ahora se guarda una traza completa de cada razonamiento de agente (Risk, Growth, Portfolio), incluyendo el proveedor, modelo, input/output y tiempo de ejecución, sentando las bases para la "Evolución Dinámica de Roles".
44. **Dynamic Role Evolution (Meta-Agent):** Se implementó el sistema `MetaAgent` en `src/learning/meta_agent.py`. Este "Gestor de Gestores" analiza el historial de operaciones (`trade_log`) vinculadas a sesiones de LLM (`llm_analysis_logs` vía `session_id`) para calcular el Win Rate de cada modelo en cada rol. Si encuentra un modelo con mejor rendimiento, actualiza dinámicamente `config.json` para promoverlo.
45. **Meta-Agent Optimization (Provider Awareness & Scoring):** Se corrigió un bug lógico en `MetaAgent.optimize_roles` donde no se detectaba el cambio de proveedor si el nombre del modelo era idéntico (ej. `ollama/llama3` vs `groq/llama3`). Además, se mejoró el cálculo de puntuación en `evaluate_performance` introduciendo un factor de amortiguación para penalizar ligeramente agentes con muy poco volumen de operaciones, favoreciendo la robustez sobre la suerte inicial.
46. **Meta-Agent Risk Metrics (Drawdown):** Se implementó el cálculo de 'Max Drawdown' en `MetaAgent.evaluate_performance` para evaluar el riesgo de los agentes, no solo su Win Rate. Esto implicó añadir las columnas `exit_price` y `pnl_percent` a la tabla `trade_log` (con migración automática), actualizar `recorder.py` y `position_manager.py` para calcular y persistir el PnL realizado, y añadir lógica de fallback para datos históricos.
47. **Meta-Agent Risk Scoring (Drawdown Penalty):** Se actualizó `MetaAgent.evaluate_performance` para penalizar modelos con alto Drawdown en la fórmula de puntuación (`score`). Se modificó `optimize_roles` para basar las promociones en este score ajustado por riesgo en lugar de solo Win Rate, permitiendo priorizar la estabilidad sobre la ganancia bruta.
48. **Agent Intelligence Dashboard (Observability):** Se añadió una nueva página "Agent Intelligence" al Dashboard (`src/dashboard/app.py`). Esta página visualiza la configuración actual de roles de agentes y muestra una tabla de líderes de rendimiento con métricas de Win Rate, Max Drawdown y Risk-Adjusted Score. Esto mejora significativamente la observabilidad de la toma de decisiones del Meta-Agent.
49. **Adaptive Strategy Selection (Genetic Weights):** Se completó la integración de `optimize_strategy` en el `MetaAgent`, migrando la lógica de `src/learning/optimizer.py`. Ahora el Meta-Agent optimiza tanto los roles de los agentes LLM como los pesos de la estrategia (Genetic Algorithm) de forma centralizada y autónoma. Se eliminó `src/learning/optimizer.py` reduciendo la deuda técnica.
50. **Synchronized Genetic Optimizer Config:** Se corrigió un desajuste crítico donde `GeneticOptimizer` usaba umbrales hardcoded (0.7) en lugar de la configuración real de la estrategia (0.1). Ahora `MetaAgent` inyecta dinámicamente `confluence_threshold` y `fng_aggression_factor` al optimizador, asegurando que la evolución de pesos sea coherente con la ejecución en vivo.
51. **Backtest Engine Modularization:** Se refactorizó `shark_tank/run_backtest.py` convirtiéndolo en un módulo reutilizable `src/backtesting/engine.py` con la clase `BacktestEngine`. Se implementó `BacktestConfigManager` para permitir la inyección de parámetros y overrides de configuración (ej. `db_path`). Esto repara la funcionalidad de backtest que estaba rota por referencias obsoletas a `optimizer.py` y habilita la futura implementación de "Adaptive Strategy Selection" permitiendo al MetaAgent ejecutar simulaciones programáticas.

52. **Backtest Unit Tests:** Se creó `tests/backtesting/test_engine.py` cubriendo `BacktestEngine` y `BacktestConfigManager`. Esto permitió detectar y corregir un bug en `ConfluenceStrategy` (`AttributeError` en `ConfigManager`), mejorando la estabilidad del sistema. Se eliminaron tests obsoletos (`test_optimizer.py`, `test_system_integrity.py`).
53. **Legacy Test Cleanup (TiburonBot & Circuit Breaker):** Se reescribió completamente `tests/test_main.py` para proporcionar una cobertura exhaustiva del bucle principal de `TiburonBot`, incluyendo inicialización, ciclos ligeros, ciclos de análisis completos (mocking de fetchers, señales y ejecución) y comandos de Telegram. Se corrigió `tests/test_circuit_breaker.py` que sufría de timeouts debido a un mocking incorrecto de `wake_event`. Además, se solucionó un `OverflowError` en el logging de `main.py` causado por tiempos infinitos en ciclos ligeros desactivados.
54. **Legacy Data Fetcher Refactoring:** Se completó la refactorización de `src/data_fetcher.py`, moviéndolo a `src/data/santiment_fetcher.py` para alinear la estructura del proyecto y evitar ambigüedades. Se actualizó el test correspondiente moviéndolo a `tests/data/test_santiment_fetcher.py`, renombrando la clase de test y actualizando los mocks. Se actualizaron las importaciones en `src/main.py` para usar la nueva ubicación.
55. **Adaptive Strategy Selection (Parameters):** Se implementó `StrategyParameterOptimizer` en `src/learning/parameter_optimizer.py` y se integró en `MetaAgent`. Ahora el sistema puede evolucionar no solo los pesos, sino también los parámetros de los indicadores técnicos (ej. `rsi_len`, `sma_len`) mediante algoritmos genéticos y backtesting simulado. Se actualizó `BacktestEngine` para pre-cargar datos y mejorar el rendimiento de la optimización.
56. **Backtest Data Self-Healing:** Se implementó el método `_generate_data_from_db` en `BacktestEngine` (`src/backtesting/engine.py`). Si el archivo de datos históricos (`data/master_ocean.csv`) no existe, el motor ahora es capaz de regenerarlo automáticamente extrayendo y procesando datos de `data/tiburon_lair.db`, asegurando la continuidad de las operaciones de optimización y backtesting sin intervención manual.
57. **Fear & Greed Historical Persistence:** Se implementó la persistencia histórica del índice Fear & Greed en la tabla `market_data` (`src/database/manager.py`) y la lógica de recuperación (`src/fear_greed/fetcher.py`). El motor de backtest (`src/backtesting/engine.py`) ahora utiliza estos datos históricos en lugar de un valor por defecto, mejorando significativamente la fidelidad de las simulaciones que dependen del sentimiento de mercado.
58. **Fear & Greed Backfill Script:** Implementado `src/scripts/backfill_fng.py` para poblar datos históricos faltantes del índice Fear & Greed en la tabla `market_data`. El script mapea timestamps a fechas UTC y consulta la historia completa de F&G para actualizar registros nulos, asegurando integridad de datos para backtesting.
59. **Parameter Optimization Correctness:** Se corrigió el mecanismo de optimización de parámetros. `BacktestConfigManager` (`src/backtesting/engine.py`) ahora implementa correctamente el fallback a la configuración real si no existe un override para el régimen actual. `StrategyParameterOptimizer` (`src/learning/parameter_optimizer.py`) ahora estructura los overrides de parámetros por régimen (ej. `{'Uptrend': params}`) para que `BacktestEngine` los aplique correctamente. Se añadió `tests/backtesting/test_config_fallback.py` para verificar esta lógica.
60. **Tests de Integración MetaAgent:** Se añadió `test_optimize_strategy_parameters` en `tests/test_meta_agent.py` para verificar el ciclo completo de optimización de parámetros de estrategia, mockeando el motor de backtest y el optimizador para asegurar que los resultados se guardan correctamente en la configuración.
61. **Tests de Integración Genética:** Se implementó `tests/learning/test_integration_genetic.py` para validar la integración real (sin mocks completos) entre `StrategyParameterOptimizer` y `BacktestEngine`. Esto asegura que el algoritmo genético converge y produce parámetros válidos utilizando datos sintéticos, verificando la estabilidad del bucle de optimización.
62. **Tiburon Oracle Persona:** Injected "TIBURÓN-01" persona into the Oracle system prompt. The Oracle now responds with a specific personality: accumulation-focused, hates losing money ("money is blood"), and ruthless efficiency, aligning with the "Shark" identity.
63. **Stability-Adjusted Fitness:** Se implementó una métrica de "estabilidad" en `StrategyParameterOptimizer` utilizando K-Fold Cross-Validation. Ahora, el optimizador penaliza estrategias que muestran alta varianza en sus resultados a través de diferentes periodos de tiempo, favoreciendo la consistencia sobre el retorno bruto. Se actualizó `BacktestEngine` para soportar filtrado por fechas.
64. **Strategy Stability Alerts (Dashboard):** Se implementó un sistema de alertas visuales en el Dashboard (`src/dashboard/app.py`). Ahora, si la puntuación de estabilidad de una estrategia optimizada cae por debajo de 0.5, se muestra una advertencia crítica ("⚠️ CRITICAL") en la sección "Agent Intelligence", recomendando una re-optimización. La lógica se encapsuló en `src/dashboard/utils.py` para facilitar pruebas unitarias.
65. **Adaptive Strategy Integration (Loop):** Se integró la llamada a `optimize_strategy_parameters` en el bucle principal de `TiburonBot` (`src/main.py`), permitiendo que el sistema optimice periódicamente sus parámetros técnicos (ej. RSI length). Se actualizó `BacktestEngine` para regenerar automáticamente datos históricos obsoletos (>24h) y se implementó la gestión de intervalos en `MetaAgent` y `ConfigManager`.
66. **Configurable Timeframe Alignment (Optimization):** Se hicieron configurables los umbrales de RSI (Overbought/Oversold) para la alineación multi-temporal en `ConfluenceStrategy`. Anteriormente estaban hardcoded (70/30). Ahora se pueden optimizar vía `StrategyParameterOptimizer` (Genetic Algorithm) e inyectar dinámicamente tanto en Backtesting como en Ejecución en Vivo. Esto permite que el sistema adapte sus vetos de tendencia secundaria a las condiciones del mercado.
67. **Visualize Effective Strategy Parameters:** Se actualizó el Dashboard (`src/dashboard/app.py`) para visualizar los parámetros de estrategia *activos* por régimen ("Uptrend", "Downtrend", "Sideways"). Anteriormente solo mostraba parámetros optimizados si existían, dejando invisible la configuración por defecto o mixta. Ahora fusiona valores por defecto del código, configuración base (`config.json`) y overrides optimizados para mostrar la "verdad" de lo que está ejecutando el bot.
68. **Adaptive Optimization of Risk & Volatility:** Se expandió `StrategyParameterOptimizer` en `src/learning/parameter_optimizer.py` para incluir parámetros de punto flotante: multiplicadores de ATR (`sl_atr_multiplier`, `tp_atr_multiplier`) y umbrales de volatilidad (`volatility_min_threshold`, `volatility_max_threshold`). Se actualizó `BacktestEngine` y `TiburonBot` para permitir la inyección y override dinámico de estos valores desde la configuración optimizada, permitiendo que el bot adapte su gestión de riesgo y filtros de volatilidad a cada régimen de mercado.
69. **Graphical Parameter Evolution (Observability):** Se implementó la persistencia histórica de parámetros optimizados en `strategy_parameter_history` (`src/database/manager.py`) y su visualización en el Dashboard (`src/dashboard/app.py`). Ahora se muestra un gráfico de líneas con la evolución de cada parámetro (ej. RSI length) y el puntaje de estabilidad a lo largo del tiempo, permitiendo analizar tendencias en la adaptación del bot a los regímenes de mercado.
71. **Alerting on Parameter Drift (Observability):** Se implementó la detección automática de desviación de parámetros en `MetaAgent`. Si un parámetro optimizado cambia más de un 20% respecto a su valor anterior, el sistema envía automáticamente una alerta de advertencia vía Telegram (`Parameter Drift Detected`), permitiendo al operador humano investigar cambios drásticos en la estrategia del bot.
72. **Parameter vs PnL Correlation (Observability):** Se añadió al Dashboard (`src/dashboard/app.py`) un gráfico de doble eje para correlacionar la evolución de parámetros de estrategia con el PnL acumulado. Esto permite visualizar el impacto de los cambios adaptativos en la rentabilidad del sistema. Incluye función `get_cumulative_pnl_history` en `src/dashboard/data.py` y tests de integración.
73. **Event Markers on PnL Charts (Causality):** Se mejoró el gráfico de correlación en el Dashboard (`src/dashboard/app.py`) añadiendo líneas verticales (Event Markers) que indican visualmente cuándo ocurrieron los eventos de optimización. Esto facilita analizar la causalidad entre cambios de parámetros y cambios en la pendiente de la curva de PnL. Se refactorizó la lógica de gráficos a `src/dashboard/charts.py` y se añadieron tests unitarios.
74. **Annotated Tooltips for Event Markers:** Se mejoró la visualización de la evolución de parámetros en el Dashboard (`src/dashboard/charts.py`). Ahora, al pasar el cursor sobre los marcadores de eventos de optimización, se muestra un tooltip detallado que lista exactamente qué parámetros cambiaron y en qué magnitud (diff), facilitando el análisis de causalidad.
75. **System Health Monitoring (Observability):** Se implementó un sistema de monitoreo de salud en el Dashboard (`src/dashboard/app.py`) respaldado por la tabla `system_metrics` en la base de datos. Permite visualizar el uso de CPU, Memoria y tiempos de ejecución de ciclos en tiempo real, mejorando la capacidad de diagnóstico de escalabilidad y estabilidad del sistema.
76. **EchoAnalyzer Efficiency Optimization:** Se refactorizó la lógica en `src/main.py` y `src/broker/position_manager.py` para que la costosa operación de reconstrucción de caché FAISS (`refresh_cache`) solo se ejecute cuando el estado de una operación cambia (PENDING -> WIN/LOSS). Esto elimina el cálculo O(N) * Assets innecesario en cada ciclo, mejorando el rendimiento y la escalabilidad.
77. **Database Index Optimization:** Se añadieron índices en `src/database/manager.py` para las columnas críticas (`timestamp`, `session_id`, `outcome`, `symbol`) en las tablas `trade_log`, `market_data`, `trade_signatures` y `llm_analysis_logs`. Esto optimiza drásticamente el rendimiento de consultas frecuentes en `EchoAnalyzer` y el Dashboard, reduciendo la latencia O(N) a O(log N) en búsquedas históricas.
78. **Externalized LLM Prompts:** Se extrajeron los prompts hardcoded de `src/signals/llm_analysis.py` a un archivo de configuración externo `src/config/prompts.json` cargado por `ConfigManager`. Esto desacopla la lógica de negocio de la "personalidad" del agente, facilitando la edición de prompts sin tocar código y pavimentando el camino para que el Meta-Agent optimice prompts dinámicamente ("Adaptive Strategy Selection").
79. **Adaptive Strategy Selection (Logic Switches):** Expanded `StrategyParameterOptimizer` and `ConfluenceStrategy` to support boolean logic switches (genes). The system can now evolve to enable/disable specific logic blocks (Volatility Filter, Abyssal Override, Echo Signal, etc.) per regime, effectively altering its decision-making architecture.
80. **Logic Switch Visualization (Dashboard):** Se actualizó el Dashboard (`src/dashboard/app.py` y `src/dashboard/charts.py`) para visualizar la evolución de los interruptores lógicos booleanos (Logic Switches) utilizando un mapa de calor (`px.imshow`). Esto permite monitorear visualmente qué módulos de decisión (ej. Volatility Filter, Echo Signal) están activos o inactivos a lo largo del tiempo, separándolos de los gráficos de parámetros numéricos continuos.
81. **Prompt Optimization (LLM):** Se expandió el `StrategyParameterOptimizer` para soportar parámetros categóricos (listas) y se actualizó `src/config/prompts.json` con variaciones de prompts (ej. `risk_analyst_paranoid` vs `risk_analyst_rational`). `LLMAnalyzer` ahora selecciona dinámicamente el estilo del prompt basado en la configuración optimizada para el régimen actual, permitiendo que el Meta-Agent evolucione la "personalidad" de sus analistas.
82. **Categorical Parameter Visualization:** Se implementó `create_categorical_scatter_chart` en `src/dashboard/charts.py` y se actualizó `src/dashboard/app.py` para visualizar la evolución de parámetros no numéricos (como personalidades de LLM) utilizando gráficos escalonados. Esto completa la observabilidad de la optimización de estrategias, permitiendo auditar cambios en `risk_analyst_style` y otros parámetros categóricos.
83. **Adaptive Mutation Rate (Genetic Algorithm):** Se implementó una lógica de mutación adaptativa en `StrategyParameterOptimizer` (`src/learning/parameter_optimizer.py`). El sistema ahora ajusta dinámicamente la tasa de mutación (entre `min_mutation_rate` y `max_mutation_rate`) basándose en la diversidad de la población (desviación estándar del fitness). Esto previene la convergencia prematura en óptimos locales y mejora la capacidad de exploración cuando la evolución se estanca.
84. **Mutation Rate Visualization (Dashboard):** Se actualizó el Dashboard (`src/dashboard/app.py` y `src/dashboard/charts.py`) para visualizar la evolución histórica de la tasa de mutación adaptativa utilizada en cada optimización. Para esto, se modificó `StrategyParameterOptimizer` y `MetaAgent` para propagar y persistir el `final_mutation_rate` en la base de datos, completando la observabilidad del algoritmo genético.
85. **Parallel Strategy Optimization (Performance):** Se implementó la ejecución paralela en `StrategyParameterOptimizer` utilizando `ProcessPoolExecutor`. Ahora la evaluación de fitness de la población genética se realiza utilizando múltiples núcleos de CPU simultáneamente. Se garantizaron entornos aislados (DB y Wallet temporales) para cada simulación mediante mejoras en `BacktestEngine` y `SimulationBroker`, previniendo condiciones de carrera y corrupcion de datos.
86. **Parameter Optimization Caching (Efficiency):** Se implementó memoization en `StrategyParameterOptimizer` para almacenar en caché los puntajes de fitness de combinaciones de parámetros ya evaluadas. Esto evita la re-ejecución costosa de backtests para individuos duplicados o élites que persisten entre generaciones, reduciendo significativamente el tiempo de computación en fases avanzadas de la evolución genética.
87. **Persistent Fitness Cache (Self-Learning):** Se implementó la persistencia de la caché de fitness en disco (`data/cache/optimizer_fitness_*.pkl`). El optimizador ahora calcula una firma única (hash) basada en el régimen de mercado y los datos históricos (longitud y fechas) para cargar resultados previos. Esto permite que el sistema "recuerde" evaluaciones pasadas entre reinicios, acelerando drásticamente la re-optimización cuando los datos no han cambiado.
88. **Persistence Verification & Robustness:** Se realizó una auditoría y verificación exhaustiva de la funcionalidad de persistencia de caché de fitness. Se confirmó mediante tests de regresión (`tests/learning/test_optimizer_persistence.py`) que el sistema crea, persiste y carga correctamente los archivos de caché entre ejecuciones, garantizando que el "aprendizaje" del bot no se pierda al reiniciar.

### 🛠️ Technical Debt
*   *None currently identified.*

### 🚀 Future Roadmap (Profitability Improvements)
*   *None currently identified.*

---

## 9. Directivas Permanentes para Ingenieros de IA

Estas reglas deben seguirse estrictamente en todas las interacciones futuras:

1.  **Transparencia de Cambios:** Siempre que se realice un fix o una mejora, debe documentarse en la sección `✅ Recent Fixes` de este documento.
2.  **Actualización de Documentación:** Cualquier cambio en la arquitectura o flujo del sistema debe reflejarse inmediatamente en `AGENTS.md` o el archivo correspondiente.
3.  **KPI Awareness:** El rendimiento del bot debe ser monitoreado y reportado a través de `report.py` y `KPI.md`. No se deben ignorar los desajustes en las métricas.
4.  **No Repetición:** Una vez que una instrucción de flujo de trabajo se ha guardado en estas directivas, se considera conocida y no debe ser consultada nuevamente al usuario.

---

## 10. Protocolo de Agente Autónomo (Jules/Ralph Wiggum)

### 📖 Prioridad de Lectura (Contexto Inicial)
Al iniciar cada iteración, el agente DEBE leer los siguientes archivos EN ESTE ORDEN:
1. `.jules/memory.md` - Memoria de iteraciones anteriores (QUÉ se hizo, QUÉ queda pendiente)
2. `AGENTS.md` secciones relevantes:
   - §10 (este protocolo)
   - §8.🛠️ Technical Debt
   - §8.🚀 Future Roadmap
   - §8.✅ Recent Fixes (para no duplicar trabajo)
3. `git log -5 --oneline` - Últimos 5 commits para contexto reciente

### 📝 Archivo de Memoria: `.jules/memory.md`
El agente debe LEER al inicio y ESCRIBIR al final de cada iteración:

```markdown
# Memoria de Iteraciones

## Última Iteración: [FECHA]
### Tarea elegida: [nombre]
### Razón de elección: [por qué esta y no otra]
### Cambios realizados:
- [archivo]: [descripción del cambio]
### Problemas encontrados:
- [problema y cómo se resolvió o quedó pendiente]
### Ideas para próximas iteraciones:
- [mejoras detectadas pero no implementadas]

---
[iteraciones anteriores abajo...]
```

### 📋 Descripción de PR (Guardar en `.jules/pr_description.md`)
Al finalizar cambios, el agente DEBE escribir una descripción de PR profesional:

```markdown
## [Título descriptivo del cambio]

### 🎯 Objetivo
[Qué problema resuelve o qué mejora aporta]

### 📝 Cambios Realizados
- `archivo1.py`: [descripción]
- `archivo2.py`: [descripción]

### 🧪 Testing
- [Cómo se verificó que funciona]

### ⚠️ Notas
- [Breaking changes, dependencias, etc.]

### 🔗 Relacionado con
- Technical Debt: [item si aplica]
- Roadmap: [item si aplica]
```

### 🔄 Flujo de Iteración
1. **LEER** memoria y contexto
2. **ELEGIR** una tarea (Bugs > Deuda > Features)
3. **IMPLEMENTAR** código completo
4. **ACTUALIZAR** AGENTS.md (mover tarea a Recent Fixes, agregar nueva deuda si la hay)
5. **ESCRIBIR** memoria y descripción de PR
6. **COMMIT** con mensaje descriptivo
