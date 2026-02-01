## Adaptive Whale Strategy & Neural Link

### 🎯 Objetivo
Evolucionar la "Estrategia de Ballenas" permitiendo que el Meta-Agent optimice dinámicamente los umbrales de "Shadowing" (seguimiento de ballenas) basándose en la volatilidad del mercado. Además, establecer un canal de confirmación en el Neural Link para mejorar la sincronización con el operador.

### 📝 Cambios Realizados
- `src/learning/parameter_optimizer.py`: Se añadieron `whale_shadow_threshold` y `whale_volatility_sensitivity` al algoritmo genético.
- `src/backtesting/engine.py`: Se implementó la lógica de señal de ballena dentro del motor de backtest para permitir su simulación y optimización.
- `src/signals/whale_alert.py`: Se refactorizó `get_signal` para aceptar parámetros inyectados (overrides) en tiempo de ejecución.
- `src/main.py`: Se conectó el `MetaAgent` con `WhaleAlertAnalyzer` pasando los parámetros optimizados. Se añadió `acknowledge_neural_link`.
- `src/utils/neural.py`: Nueva utilidad para gestionar la escritura en `NEURAL_LINK.md`.

### 🧪 Testing
- Se creó `tests/learning/test_whale_optimization.py` que verifica:
    1. Que el optimizador genera individuos con los nuevos parámetros de ballena.
    2. Que el motor de backtest ejecuta simulaciones correctamente aplicando estos parámetros sobre datos mockeados.
- Se ejecutaron tests existentes de señales para asegurar no regresión.

### ⚠️ Notas
- La optimización de la estrategia de ballenas requiere datos históricos de `exchange_inflow` y `exchange_outflow` en la base de datos.

### 🔗 Relacionado con
- Roadmap: Adaptive Strategy Logic
- Neural Link Request: "recordar esto" (Sincronización)
