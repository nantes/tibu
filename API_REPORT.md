# Reporte de APIs y Alternativas Gratuitas para TIBURÓN-01

Este documento detalla las APIs necesarias para operar el sistema TIBURÓN-01 en local, incluyendo sus usos, limitaciones y alternativas gratuitas.

## 1. APIs Esenciales (Configuración en `.env`)

### 1.1 Santiment (`SANTIMENT_API_KEY`)
*   **Uso:** Métricas On-chain (flujos de entrada/salida de exchanges), volumen social, desarrollo de GitHub. Es el "olfato" principal del tiburón.
*   **Tier Gratuito:** Limitado. Datos con retraso (24h+), métricas restringidas.
*   **Alternativa:**
    *   **Gratis (Limitada):** Usar la API gratuita de Santiment con las restricciones de tiempo. El bot puede funcionar, pero las señales on-chain serán menos precisas para intradía.
    *   **Alternativa Externa:** Coinglass o CryptoQuant (tienen tiers gratuitos limitados), pero requeriría modificar el código (`src/data/santiment_fetcher.py`).
    *   **Solución Recomendada:** Si es solo para pruebas locales, puedes desactivar la lógica on-chain o usar datos simulados.

### 1.2 MEXC (`MEXC_API_KEY`, `MEXC_API_SECRET`)
*   **Uso:** Ejecución de órdenes y obtención de datos de mercado (velas OHLCV).
*   **Tier Gratuito:** **Totalmente Gratis**. No necesitas depositar fondos para usar la API de lectura de datos. Solo necesitas una cuenta verificada.
*   **Alternativa:** `ccxt` soporta cientos de exchanges. Si prefieres Binance o Bybit, puedes cambiar la configuración en `config.json` y usar sus APIs (también gratuitas para lectura).

### 1.3 NewsAPI (`NEWS_API_KEY`)
*   **Uso:** Análisis de sentimiento de noticias globales.
*   **Tier Gratuito:** **Gratis para Desarrollo (Localhost)**. Permite 100 peticiones al día y búsqueda de noticias con hasta un mes de antigüedad. Perfecto para pruebas locales.
*   **Alternativa:**
    *   **CryptoPanic API:** Tiene un tier gratuito generoso y es específico de cripto.
    *   **RSS Feeds:** Implementar un lector de RSS de sitios como CoinDesk (requiere desarrollo).

### 1.4 StockTwits (`STOCKTWITS_ACCESS_TOKEN`)
*   **Uso:** Análisis de sentimiento social (comentarios de retail).
*   **Tier Gratuito:** La API pública tiene límites de tasa (rate limits) pero es gratuita para uso moderado.
*   **Alternativa:** Scraping de Twitter/X (difícil y costoso hoy día) o Reddit (API gratuita pero con límites estrictos). StockTwits sigue siendo la mejor opción gratuita y sencilla.

### 1.5 Whale Alert (`WHALE_ALERT_API_KEY`)
*   **Uso:** Detección de grandes transacciones (Ballenas).
*   **Tier Gratuito:** **Gratis**. Permite rastrear transacciones mayores a $500k con cierto retraso (a veces 1 hora). Suficiente para swing trading, limitado para scalping.
*   **Alternativa:** Monitorizar grandes volúmenes en el libro de órdenes del exchange directamente (ya implementado en `src/microstructure/LiquidityAnalyzer`).

### 1.6 LLM Provider (`OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GEMINI_API_KEY`)
*   **Uso:** El "Cerebro Profundo" (análisis de contexto, razonamiento complejo).
*   **Costo:** Pago por uso (tokens).
*   **Alternativa Totalmente Gratuita (Local):** **Ollama**.
    *   Descarga Ollama en [ollama.com](https://ollama.com).
    *   Ejecuta `ollama run llama3`.
    *   Configura en `config.json`: `"provider": "ollama"`.
    *   **Ventaja:** Privacidad total, costo cero. **Desventaja:** Requiere buen hardware (GPU recomendada, o CPU moderna con RAM rápida).

---

## 2. Resumen de Estrategia "Coste Cero"

Para ejecutar TIBURÓN-01 sin gastar dinero en suscripciones:

1.  **Market Data:** Usa **MEXC** (gratis) para precios.
2.  **Trading:** Usa el modo `paper_trading_mode: true` en `config.json`.
3.  **LLM:** Usa **Ollama** (Llama 3 o Mistral) en tu máquina local.
4.  **Noticias:** Usa la key gratuita de **NewsAPI**.
5.  **Social:** Usa la API pública de **StockTwits**.
6.  **On-chain:** Usa la key gratuita de **Santiment** (aceptando el retraso) o deshabilita el peso de `onchain` en `config.json` (poniéndolo a 0.0).
7.  **Whale Alert:** Usa la key gratuita.

## 3. Pasos para Configurar

1.  Copia `.env.example` a `.env`.
2.  Regístrate en los servicios mencionados para obtener las keys gratuitas.
3.  Rellena el archivo `.env`.
4.  Si usas Ollama, asegúrate de que el servidor esté corriendo (`ollama serve`).
5.  Ejecuta el bot con `python -m src.main`.
