## Restoration of Missing Data Fetchers

### 🎯 Objetivo
Restaurar los archivos `src/data/macro_fetcher.py` y `src/data/mexc_fetcher.py` que, según `AGENTS.md` y `EcosystemAnalyzer`, deberían existir pero estaban ausentes. Esto corrige `ImportError` en el análisis de correlación y cumple con la documentación del sistema.

### 📝 Cambios Realizados
- `src/data/macro_fetcher.py`: Implementado fetcher de datos macro (S&P500, DXY) usando `yfinance`.
- `src/data/mexc_fetcher.py`: Implementado fetcher de velas OHLCV para MEXC usando `requests`.
- `.gitignore`: Corregido bug donde `data/` ignoraba recursivamente `src/data/`. Cambiado a `/data/`.
- `tests/data/test_macro_fetcher.py`: Tests unitarios para macro fetcher.
- `tests/data/test_mexc_fetcher.py`: Tests unitarios para MEXC fetcher.

### 🧪 Testing
- Ejecutado `tests/correlation/test_correlation_analyzer.py`: PASA (antes fallaba por ImportError).
- Ejecutados nuevos tests en `tests/data/`: PASAN.

### ⚠️ Notas
- Se detectó que `.gitignore` estaba mal configurado para la estructura del proyecto.

### 🔗 Relacionado con
- Technical Debt: Restauración de archivos faltantes.
- Recent Fixes: Item 38.
