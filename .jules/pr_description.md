## feat: integrate adaptive strategy parameter optimization into main loop

### 🎯 Objetivo
Integrar completamente la optimización adaptativa de parámetros (ej. RSI length) en el bucle principal de ejecución de `TiburonBot`. Anteriormente, el código para optimizar parámetros existía pero no se llamaba automáticamente. Además, se resuelve el problema de que el motor de backtest (usado para la optimización) podía estar utilizando datos históricos obsoletos.

### 📝 Cambios Realizados
- `src/backtesting/engine.py`:
    - Se añadió el argumento `data_freshness_hours` al constructor.
    - Se actualizó `_load_data` para verificar la antigüedad del archivo `master_ocean.csv` y regenerarlo desde la base de datos si es más antiguo que el umbral (default 24h).
- `src/config/manager.py`:
    - Se añadieron getters/setters para `last_parameter_optimization_timestamp` y `parameter_optimization_interval_hours`.
- `src/learning/meta_agent.py`:
    - Se implementó `should_optimize_parameters()` para verificar si ha pasado el intervalo configurado (24h).
    - Se actualizó `optimize_strategy_parameters()` para utilizar el `BacktestEngine` con control de frescura y guardar el timestamp al finalizar.
- `src/main.py`:
    - Se añadió la llamada condicional a `optimize_strategy_parameters` dentro del bloque de tareas globales del ciclo completo.
- `tests/test_meta_agent.py`:
    - Se actualizaron los tests unitarios para mockear correctamente las nuevas llamadas y estructuras de retorno.

### 🧪 Testing
- **Unit Tests:** Ejecutado `python -m pytest tests/backtesting/test_engine.py tests/test_meta_agent.py tests/test_main.py` exitosamente.
- **Verification Script:** Se creó y ejecutó un script temporal `tests/scripts/test_data_freshness.py` para validar la lógica de regeneración de datos ante archivos obsoletos.

### ⚠️ Notas
- La optimización de parámetros utiliza un algoritmo genético que puede ser computacionalmente costoso. Se ejecuta por defecto cada 24 horas y bloquea el ciclo durante su ejecución. Futuras mejoras podrían mover esto a un proceso en segundo plano.

### 🔗 Relacionado con
- Technical Debt: Integración incompleta de Adaptive Strategy Selection.
- Roadmap: Mejora de la autonomía del sistema.
