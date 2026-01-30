## Arquitectura Multi-Activo (Fundación)

### 🎯 Objetivo
Eliminar la limitación de "Activo Único" (Single-Asset Limitation) refactorizando el núcleo del sistema para soportar el análisis y trading de múltiples criptomonedas simultáneamente en un solo ciclo de ejecución.

### 📝 Cambios Realizados
- **Configuración (`src/config/manager.py`)**: Se introdujo `get_target_slugs()` para leer una lista de activos desde `config.json` (manteniendo retrocompatibilidad con `target_slug`).
- **Base de Datos (`src/database/manager.py`)**: Se añadió la columna `symbol` a la tabla `trade_log` y se implementó la lógica de migración automática para bases de datos existentes.
- **Gestión de Posiciones (`src/broker/position_manager.py`)**: Se actualizó `check_and_update_trades` para filtrar operaciones pendientes por símbolo, evitando cruces de datos entre activos.
- **Registro de Trades (`src/trade_recorder/recorder.py`)**: `record_trade` ahora persiste el símbolo del activo operado.
- **Análisis de Ecosistema (`src/correlation/analyzer.py`)**: `EcosystemAnalyzer` fue refactorizado para ser dinámico, aceptando el activo objetivo como argumento en cada ciclo de análisis en lugar de estar atado a uno solo en la inicialización.
- **Núcleo del Bot (`src/main.py`)**:
    - Se refactorizó el bucle principal (`run`, `run_light_cycle`, `_run_analysis_cycle`) para iterar sobre la lista de activos objetivo.
    - Se implementó un diccionario de `LiquidityAnalyzer`s (`self.liquidity_analyzers`) para mantener el estado (VOI) independiente para cada activo.

### 🧪 Testing
- Se ejecutó `tests/test_main.py` (actualizado) para verificar que la inicialización del bot y la gestión de configuración funcionan correctamente bajo la nueva arquitectura.
- Se verificó la migración de base de datos mediante scripts temporales, confirmando la adición de la columna `symbol`.
- Se restauraron módulos dummy faltantes (`mexc_fetcher`, `macro_fetcher`) para asegurar la integridad del entorno de pruebas.

### ⚠️ Notas
- Este cambio sienta las bases arquitectónicas. Para escalar a un gran número de activos (50+), se requerirán optimizaciones adicionales de rendimiento (batch fetching) para evitar límites de API.

### 🔗 Relacionado con
- Technical Debt: Single-Asset Limitation (Resuelto)
