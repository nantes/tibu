## Backtest Data Self-Healing

### 🎯 Objetivo
Habilitar la capacidad de auto-recuperación del motor de backtest (`BacktestEngine`) para que pueda regenerar el archivo maestro de datos (`data/master_ocean.csv`) a partir de la base de datos principal (`data/tiburon_lair.db`) si este no existe. Esto elimina una dependencia manual crítica y asegura que la optimización de estrategias pueda ejecutarse de forma autónoma.

### 📝 Cambios Realizados
- `src/backtesting/engine.py`:
  - Se implementó el método `_generate_data_from_db` que se conecta a la base de datos SQLite real.
  - Se añadió lógica para mapear las columnas de la DB (`market_data`) al formato esperado por el backtest (CSV), incluyendo el cálculo del sentimiento fusionado (`sentiment_balance_total`) y el manejo de datos faltantes (ej. Fear & Greed).
  - Se modificó `_load_data` para intentar regenerar el archivo antes de fallar.

### 🧪 Testing
- Se creó y ejecutó un script de verificación (`tests/verify_data_generation.py`) que simuló la ausencia del archivo CSV y confirmó su correcta generación a partir de una base de datos temporal con datos de muestra.
- Se ejecutaron los tests existentes (`tests/backtesting/test_engine.py`) para asegurar que no hubo regresiones en la funcionalidad del motor.

### ⚠️ Notas
- La regeneración de datos asume un valor neutral (50) para el índice Fear & Greed, ya que este dato no se está persistiendo históricamente en la base de datos actual. Esto se ha documentado como deuda técnica.

### 🔗 Relacionado con
- Technical Debt: Backtest Data Dependency (Resuelto)
- Roadmap: Adaptive Strategy Selection (Habilitador)
