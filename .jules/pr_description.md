## Sensory Health Check (Protocolo de Protección de Datos)

### 🎯 Objetivo
Evitar el "Zombie Trading" (operar con valores neutrales por defecto) cuando fallan múltiples fuentes de datos (Santiment, Bybit, etc.). Se establece un umbral mínimo de "salud sensorial" para permitir la caza.

### 📝 Cambios Realizados
- `src/main.py`: Implementación del `check_sensory_health` dentro del ciclo de análisis. Verifica disponibilidad de Price, Sentiment, Derivatives, Onchain, Microstructure, y F&G. Si `active_sensors / total < 0.5`, se aborta.
- `config.json`: Añadido `sensory_health_threshold` (default 0.5).
- `src/config/manager.py`: Soporte para la nueva configuración.
- `src/data/mexc_fetcher.py` y `macro_fetcher.py`: Restaurados archivos dummy faltantes que rompían los tests.

### 🧪 Testing
- **Unit Test:** `tests/test_health_check.py` simula fallos parciales de API y verifica que `engine.analyze` no sea llamado si la salud es crítica.
- **Regression:** `tests/test_main.py` pasa correctamente.

### ⚠️ Notas
- Si Santiment falla completamente, ahora el bot dejará de operar ese activo en lugar de asumir sentimiento neutral.

### 🔗 Relacionado con
- Technical Debt: Error Handling / Garbage In, Neutral Out.
