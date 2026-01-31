## Visualización de Estabilidad de Optimización de Estrategia

### 🎯 Objetivo
Habilitar la visualización de la métrica de "estabilidad" (fitness score) del optimizador de parámetros de estrategia en el Dashboard (página "Agent Intelligence"). Esto proporciona transparencia sobre la calidad y robustez de los parámetros evolucionados para cada régimen de mercado.

### 📝 Cambios Realizados
- `src/learning/parameter_optimizer.py`: Se modificó el método `optimize` para retornar una tupla `(best_params, best_fitness)` en lugar de solo los parámetros.
- `src/learning/meta_agent.py`: Se actualizó `optimize_strategy_parameters` para recibir la tupla y guardar el score de fitness como `_stability_score` dentro de los parámetros optimizados en `config.json`.
- `tests/learning/test_integration_genetic.py`: Se actualizó el test de integración para manejar la nueva firma de retorno de `optimize`.
- `src/dashboard/app.py`: Se añadió una nueva sección "Strategy Optimization Stability" en la página "Agent Intelligence" que lee, tabula y grafica los scores de estabilidad desde la configuración.
- `requirements.txt`: Se añadieron `streamlit` y `plotly` como dependencias explícitas.

### 🧪 Testing
- Se ejecutó `python -m pytest tests/learning/test_integration_genetic.py` para verificar que el cambio en la firma de `optimize` funciona correctamente y no rompe la integración.
- Se verificó visualmente el dashboard utilizando un script de Playwright (`verify_dashboard.py`) que confirmó la presencia de la nueva sección "Strategy Optimization Stability".
- Se comprobó que el código maneja correctamente la ausencia de scores (mostrando "N/A").

### ⚠️ Notas
- Este cambio introduce un campo "oculto" (`_stability_score`) en `config.json` dentro de `optimized_parameters`. `BacktestEngine` ignora este campo extra, por lo que no afecta la lógica de trading.

### 🔗 Relacionado con
- Mejoras Propias: Visualización de métricas internas en el Dashboard.
