## Optimize EchoAnalyzer Cache Refresh Frequency

### 🎯 Objetivo
Reducir la carga computacional y de base de datos durante los ciclos de análisis. Anteriormente, `EchoAnalyzer.refresh_cache()` se ejecutaba incondicionalmente para cada activo en cada ciclo, reconstruyendo el índice FAISS. Esto es una operación O(N) * Assets innecesaria si no han ocurrido nuevos trades. La optimización asegura que el caché solo se refresque cuando realmente cambia el estado de una operación (PENDING -> WIN/LOSS).

### 📝 Cambios Realizados
- `src/broker/position_manager.py`: La función `check_and_update_trades` ahora retorna un valor booleano (`True` si hubo actualizaciones de trades, `False` en caso contrario).
- `src/main.py`: Se refactorizó `_run_analysis_cycle` para capturar el valor de retorno de `check_and_update_trades` y utilizarlo como condición para ejecutar `self.echo_analyzer.refresh_cache()`.

### 🧪 Testing
- `tests/test_main.py`:
    - Se actualizó `test_run_analysis_cycle_long_signal` para simular una actualización de trade y verificar que `refresh_cache` se llama.
    - Se añadió `test_run_analysis_cycle_no_trade_update` para simular un ciclo sin cambios y verificar que `refresh_cache` **NO** se llama.
- Se ejecutaron todos los tests de `tests/test_main.py` exitosamente.

### ⚠️ Notas
- No hay breaking changes.
- Mejora transparente de rendimiento.

### 🔗 Relacionado con
- Technical Debt: EchoAnalyzer Efficiency
