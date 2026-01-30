## Dashboard de Control (Observability)

### 🎯 Objetivo
Proporcionar una interfaz visual (Streamlit) para monitorear en tiempo real el estado del bot, los KPIs de rendimiento (Win Rate, PnL simulado) y la inteligencia de mercado (Precios, Señales), facilitando la observabilidad del sistema autónomo sin depender exclusivamente de logs.

### 📝 Cambios Realizados
- `src/dashboard/app.py`: Aplicación principal de Streamlit con navegación y visualización de datos.
- `src/dashboard/data.py`: Capa de acceso a datos para consultar SQLite (`tiburon_lair.db`) de forma eficiente.
- `run_dashboard.sh`: Script helper para lanzar el dashboard fácilmente.
- `requirements.txt`: Añadidas dependencias `streamlit` y `plotly`.
- `src/data/mexc_fetcher.py`, `src/data/macro_fetcher.py`, `src/data/whale_alert_fetcher.py`: Restaurados archivos dummy faltantes para asegurar la integridad de los tests y el CI.

### 🧪 Testing
- Se verificó la instalación de dependencias y la ejecución de `src/dashboard/data.py` mediante scripts one-liner.
- Se ejecutaron los tests unitarios (`pytest tests/test_main.py`, `tests/test_analysis.py`) para asegurar que no hay regresiones en el núcleo del bot.
- Se confirmó que el dashboard puede leer la base de datos (incluso vacía) sin crashear.

### ⚠️ Notas
- El dashboard lee de `data/tiburon_lair.db`. Si la base de datos no existe o está vacía, muestra mensajes informativos.
- El PnL mostrado en "Performance" es una simulación basada en los porcentajes de TP/SL configurados, ya que el log de trades actual solo almacena el resultado (WIN/LOSS) binario.

### 🔗 Relacionado con
- Roadmap: Dashboard de Control (Completado)
