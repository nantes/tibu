## 2025-05-24 - [Santiment Network Latency & Indicator Redundancy]
**Learning:** Sequential network requests for multiple metrics (OHLCV, sentiment, flows) were the primary bottleneck in the analysis cycle. Additionally, `MarketDataContext` precomputes indicators that `get_technical_signal` often recalculates with the same parameters, wasting CPU.
**Action:** Use GraphQL aliases to batch multiple metrics into a single network request. Implement a column-existence check in `get_technical_signal` to reuse precomputed indicators from the context.
