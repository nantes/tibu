## Feat: Whale Echo Integration (Memory for Shadowing)

### 🎯 Objetivo
Habilitar la "Memoria Contextual" para el protocolo de "Whale Shadowing".
El sistema ahora recordará específicamente si seguir a las ballenas (Shadowing) ha resultado en victorias o derrotas en el pasado, y utilizará esta información para vetar o confirmar futuras operaciones de Shadowing.

### 📝 Cambios Realizados
- `src/database/manager.py`: Añadida columna `whale_alert` a `trade_log` y `whale_alert_signal` a `trade_signatures` (con migración automática).
- `src/trade_recorder/recorder.py`: Actualizado para persistir la señal de `whale_alert` en la base de datos.
- `src/signals/echo.py`: Añadido `whale_alert_signal` al vector de características de `EchoAnalyzer`. Esto permite que el sistema encuentre "ecos" basados en si hubo actividad de ballenas similar en el pasado.
- `tests/signals/test_echo.py`: Actualizados los tests unitarios para reflejar el nuevo esquema de vectores.

### 🧪 Testing
- **Nuevo Test de Integración:** `tests/integration/test_whale_echo_integration.py` verifica que si una operación de Shadowing resultó en pérdida, el Echo Sense devuelve -1 (Veto) ante una situación idéntica.
- **Regression Testing:** Se ejecutaron y pasaron `tests/signals/test_echo.py` y `tests/trade_recorder/test_recorder.py`.

### ⚠️ Notas
- La base de datos existente migrará automáticamente al iniciar.
- Las operaciones pasadas tendrán `NULL` (o 0.0 tras migración implícita si se manejara así, pero SQLite permite NULL) en la columna de ballenas, por lo que el sistema "aprenderá" sobre ballenas solo a partir de ahora.

### 🔗 Relacionado con
- Roadmap: Echo Integration for Whale Shadowing (Survival/Curiosity)
- Memory: "Verificar si el Shadowing ha sido rentable históricamente"
