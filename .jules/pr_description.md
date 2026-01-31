## Database Index Optimization

### 🎯 Objetivo
Mejorar el rendimiento de las consultas a la base de datos, que es un cuello de botella crítico para la escalabilidad del sistema. Específicamente, optimizar `EchoAnalyzer` (que consulta todo el historial de trades) y el Dashboard (que muestra datos históricos y métricas agregadas).

### 📝 Cambios Realizados
- `src/database/manager.py`: Añadidos índices a las tablas `trade_log`, `market_data`, `trade_signatures`, y `llm_analysis_logs`.
    - `idx_trade_log_timestamp`
    - `idx_trade_log_session_id`
    - `idx_trade_log_outcome`
    - `idx_trade_log_regime`
    - `idx_market_data_symbol_timestamp`
    - etc.
- `tests/database/test_indices.py`: Nuevo test para verificar que los índices se crean correctamente y que las queries básicas funcionan.

### 🧪 Testing
- **Unit Test**: `tests/database/test_indices.py` pasa exitosamente, verificando la existencia de los índices en `sqlite_master`.
- **Regression Test**: `tests/database/test_manager.py` pasa exitosamente, confirmando que la inicialización de la DB y otras funciones no se rompieron.
- **Safety Check**: Se aseguró que la creación de índices ocurra *después* de la migración de columnas para evitar crashes en DBs antiguas que se están actualizando.

### ⚠️ Notas
- Los índices se crean con `IF NOT EXISTS`, por lo que es seguro desplegar esto sobre bases de datos existentes.
- El orden de ejecución en `_create_tables` es crítico: Migración de columnas -> Creación de índices.

### 🔗 Relacionado con
- Technical Debt: Database Optimization / Scalability.
