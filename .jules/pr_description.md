## Synchronize Genetic Optimizer with Live Strategy Config

### 🎯 Objetivo
Corregir una discrepancia crítica donde el `GeneticOptimizer` utilizaba umbrales de decisión hardcoded (0.7) en lugar de los valores reales configurados en `config.json` (0.1), lo que provocaba que la optimización de pesos evolucionara hacia una estrategia desconectada de la realidad operativa del bot.

### 📝 Cambios Realizados
- `src/learning/genetic.py`: Se refactorizó la clase `GeneticOptimizer` para aceptar `confluence_threshold` y `fng_aggression_factor` en su constructor y utilizar estos valores dinámicos en el cálculo de `_calculate_fitness`.
- `src/learning/meta_agent.py`: Se actualizó el método `optimize_strategy` para recuperar estos parámetros desde `ConfigManager` e inyectarlos al instanciar el optimizador.
- `tests/test_meta_agent.py`: Se actualizó `test_optimize_strategy_updates_weights` para verificar que los parámetros de configuración se pasan correctamente al mock de `GeneticOptimizer`.

### 🧪 Testing
- Se ejecutó `python3 -m unittest tests/test_meta_agent.py` verificando que la inyección de dependencias funciona correctamente.
- Se ejecutó `python3 -m unittest tests/test_genetic_optimizer.py` para asegurar que no hubo regresiones en la lógica base del optimizador.

### ⚠️ Notas
- Este cambio es fundamental para que la "Selección de Estrategia Adaptativa" funcione realmente. Sin esto, el Meta-Agent estaba optimizando para un juego diferente al que se estaba jugando.

### 🔗 Relacionado con
- Technical Debt: Fix hardcoded values in optimization logic.
- Roadmap: Adaptive Strategy Selection (Improvement).
