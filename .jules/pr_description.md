## Adaptive Strategy Logic via Genetic Switches

### 🎯 Objetivo
Enable the `MetaAgent` to evolve not just numerical parameters (e.g., RSI length) but also the *decision logic structure* itself. This allows the system to autonomously decide, for example, to disable the "Volatility Filter" in certain regimes or ignore "Echo Signals" if they prove detrimental, effectively selecting its own strategy architecture.

### 📝 Cambios Realizados
- `src/strategies/confluence.py`: Refactored `ConfluenceStrategy` to accept optional boolean flags (`use_volatility_filter`, `use_echo_signal`, etc.) via `**kwargs`. Wraps key decision blocks in conditional checks.
- `src/learning/parameter_optimizer.py`: Expanded the genetic algorithm's gene pool to include these boolean switches (ranges 0-1), allowing them to be mutated and selected based on fitness.

### 🧪 Testing
- Created `tests/strategies/test_adaptive_logic.py` to verify that toggling each flag correctly enables/disables the corresponding logic block (Volatility, Abyssal Override, Echo, Ecosystem Veto).
- Ran existing `tests/backtesting/test_engine.py` and `tests/test_main.py` to ensure no regressions in the default behavior (defaults to enabled).

### ⚠️ Notas
- Default behavior remains unchanged (all switches default to 1/True).
- These new parameters will appear in `config.json` under `optimized_parameters` after the next optimization cycle.

### 🔗 Relacionado con
- Roadmap: Adaptive Strategy Selection (Logic)
