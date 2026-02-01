## Adaptive Mutation Rate for Strategy Optimizer

### 🎯 Objetivo
Improve the Genetic Algorithm used for strategy parameter optimization by implementing an Adaptive Mutation Rate. This prevents premature convergence to local optima (by increasing mutation when diversity is low) and improves convergence speed when diversity is high (by decreasing mutation).

### 📝 Cambios Realizados
- `src/learning/parameter_optimizer.py`:
    - Added `min_mutation_rate` (0.05) and `max_mutation_rate` (0.5) to `__init__`.
    - Implemented adaptive logic in `optimize()`: calculates population fitness standard deviation. If `std < 1.0` (low diversity), mutation rate is boosted. Otherwise, it decays.
    - Updated `_mutate()` to use `self.current_mutation_rate`.
- `tests/learning/test_parameter_optimizer.py`:
    - Added `test_adaptive_mutation` to verify the adaptive behavior.
    - Updated existing tests to reflect variable mutation rate attribute.

### 🧪 Testing
- Ran `python -m pytest tests/learning/test_parameter_optimizer.py`.
- Verified that `test_adaptive_mutation` passes, confirming that mutation rate increases on stagnation and decreases on high diversity.

### ⚠️ Notas
- None. Backward compatible (default initial rate remains 0.2).

### 🔗 Relacionado con
- Mejora propia (Self-improvement)
