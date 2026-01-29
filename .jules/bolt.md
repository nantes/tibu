## 2025-05-24 - [Santiment Network Latency & Indicator Redundancy]
**Learning:** Sequential network requests for multiple metrics (OHLCV, sentiment, flows) were the primary bottleneck in the analysis cycle. Additionally, `MarketDataContext` precomputes indicators that `get_technical_signal` often recalculates with the same parameters, wasting CPU.
**Action:** Use GraphQL aliases to batch multiple metrics into a single network request. Implement a column-existence check in `get_technical_signal` to reuse precomputed indicators from the context.

## 2026-01-29 - [VOI Integration & Analysis Engine Refactor]
**Learning:** `get_microstructure_signal` was instantiating `LiquidityAnalyzer` on every call, causing state loss and preventing VOI (Volume Order Imbalance) from calculating deltas. Additionally, `AnalysisEngine` signature did not support `market_context` for multi-timeframe analysis despite `main.py` passing it.
**Action:** Persisted `LiquidityAnalyzer` in `TiburonBot`, updated `get_microstructure_signal` to use the instance and combine Wall+VOI signals. Refactored `AnalysisEngine` and `BaseStrategy` to accept `market_context`. Fixed `mexc_fetcher` import error.
