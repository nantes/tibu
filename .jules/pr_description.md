## feat: Implement Real MEXC and Macro Fetchers (Resolution of Dummy Debt)

### 🎯 Objetivo
Resolver la deuda técnica crítica reemplazando las implementaciones dummy de `mexc_fetcher` y `macro_fetcher` con lógica real de fetching de datos. Esto asegura que el `TiburonBot` y el `EcosystemAnalyzer` operen con datos de mercado y macroeconómicos reales, eliminando el riesgo de "Garbage In".

### 📝 Cambios Realizados
- `src/data/mexc_fetcher.py`: Implementado cliente para la API pública de MEXC (`/api/v3/klines`) utilizando `requests`. Incluye lógica de mapeo de intervalos ('1h' -> '60m') y conversión a DataFrame con índice UTC.
- `src/data/macro_fetcher.py`: Implementado fetcher para Yahoo Finance utilizando la librería `yfinance`. Normaliza las columnas a minúsculas y asegura que el índice de tiempo sea UTC-aware para consistencia con los datos de cripto.
- `tests/data/test_mexc_fetcher.py`: Añadidos tests unitarios validando éxito, respuesta vacía, y lógica de reintentos ante fallos de red.
- `tests/data/test_macro_fetcher.py`: Añadidos tests unitarios mockeando `yfinance` para validar la estructura del DataFrame devuelto.

### 🧪 Testing
- Ejecución de nuevos tests unitarios con `pytest`: `python3 -m pytest tests/data/`. Resultado: 5 tests pasados.
- Verificación de imports en `src/main.py` para asegurar que no hay regresiones de integración.

### ⚠️ Notas
- Se añadió `requests` y `yfinance` como dependencias críticas (ya presentes en `requirements.txt`).
- `mexc_fetcher` asume que la API de MEXC sigue el estándar de respuesta de lista de listas (tipo Binance).

### 🔗 Relacionado con
- Technical Debt: Dummy Fetchers implementation.
