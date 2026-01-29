## 2025-05-24 - [Santiment Network Latency & Indicator Redundancy]
**Learning:** Sequential network requests for multiple metrics (OHLCV, sentiment, flows) were the primary bottleneck in the analysis cycle. Additionally, `MarketDataContext` precomputes indicators that `get_technical_signal` often recalculates with the same parameters, wasting CPU.
**Action:** Use GraphQL aliases to batch multiple metrics into a single network request. Implement a column-existence check in `get_technical_signal` to reuse precomputed indicators from the context.

## 2025-05-25 - [Global Macro Correlation & Data Alignment]
**Learning:** Purely crypto-correlated analysis misses the broader market context (Risk-On/Risk-Off regimes driven by DXY/SPX). Also, correlating data arrays without strict timestamp alignment is risky when data sources have gaps.
**Action:** Implemented `MacroFetcher` using `yfinance` to pull DXY/SPX data. Refactored `EcosystemAnalyzer` and `PriceFetcher` to use `pd.DatetimeIndex` for scientifically correct, time-aligned correlations. Added inversion logic for DXY to align "Risk-On" signals.
