## Migrate price_fetcher to MEXC

### 🎯 Objetivo
Eliminar la dependencia de la API de Binance en `price_fetcher.py` y consolidar la obtención de datos de precios utilizando la API de MEXC (vía `mexc_fetcher.py`). Esto asegura que los datos utilizados para el análisis sean consistentes con los del exchange de ejecución, reduciendo riesgos de discrepancia de precios.

### 📝 Cambios Realizados
- `src/data/mexc_fetcher.py`: Se añadió la función `get_ticker_price(symbol)` con soporte de reintentos (`@retry_with_backoff`) para obtener el precio actual.
- `src/data/price_fetcher.py`: Se refactorizó completamente para eliminar `requests` y la URL de Binance. Ahora importa y delega en `get_mexc_candles` y `get_ticker_price` de `mexc_fetcher`. Mantiene la interfaz original (`get_live_price` devuelve `float`, `get_price_history` devuelve `pd.Series`).
- `tests/data/test_mexc_fetcher.py`: Se actualizaron los tests para incluir pruebas unitarias de `get_ticker_price`.
- `tests/data/test_price_fetcher.py`: Se creó un nuevo archivo de tests para verificar que `price_fetcher` delega correctamente las llamadas y formatea los datos como se espera.

### 🧪 Testing
- Se ejecutaron los tests unitarios con `python -m unittest tests/data/test_mexc_fetcher.py tests/data/test_price_fetcher.py`.
- Resultado: `Ran 11 tests in 0.023s OK`.

### ⚠️ Notas
- `get_price_history` mantiene el valor por defecto `interval='1h'`, el cual es mapeado internamente por `mexc_fetcher` a `'60m'` (formato de MEXC).
- Se requiere `pandas` instalado en el entorno (añadido via `pip install -r requirements.txt`).

### 🔗 Relacionado con
- Technical Debt: Consolidación de proveedores de datos.
- Roadmap: Estabilidad y consistencia de ejecución.
