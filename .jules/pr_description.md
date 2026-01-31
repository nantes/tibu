## feat: Implement Fear & Greed Backfill Script

### 🎯 Objetivo
Resolver la deuda técnica identificada en `AGENTS.md` ("Legacy Data in Market Data"). Las filas antiguas en la tabla `market_data` tenían valores `NULL` para `fear_greed_index` ya que esta columna se añadió recientemente. Este PR introduce un script para poblar estos valores utilizando datos históricos de la API de Fear & Greed.

### 📝 Cambios Realizados
- `src/scripts/backfill_fng.py`: Nuevo script utilitario que:
  - Descarga el historial completo del índice Fear & Greed.
  - Identifica filas en `market_data` con `fear_greed_index IS NULL`.
  - Mapea los timestamps de mercado a fechas UTC y asigna el valor diario de F&G correspondiente.
  - Soporta modo `--dry-run` para verificación segura.
- `tests/scripts/test_backfill_fng.py`: Suite de pruebas unitarias que verifica:
  - Correcta actualización de la base de datos (mockeada).
  - Manejo de fechas y timestamps.
  - Funcionalidad del modo dry-run.

### 🧪 Testing
- Se ejecutaron pruebas unitarias con `pytest tests/scripts/test_backfill_fng.py`, verificando que el script actualiza correctamente los valores nulos basándose en la fecha simulada.
- Se verificó la instalación de dependencias y la estructura del proyecto.

### ⚠️ Notas
- Este script está diseñado para ejecutarse manualmente una vez (`python src/scripts/backfill_fng.py`) para sanear la base de datos histórica.
- No introduce cambios en el bucle principal de trading (`TiburonBot`).

### 🔗 Relacionado con
- Technical Debt: Legacy Data in Market Data (Resuelto)
