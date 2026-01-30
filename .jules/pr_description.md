## feat: Integrate Google Trends ("The Satellite Sense")

### 🎯 Objetivo
Integrar datos alternativos de Google Trends como un nuevo "sentido" (Satellite Sense) para detectar niveles extremos de interés retail (FOMO) o apatía, actuando como indicador contrarian en la estrategia de confluencia.

### 📝 Cambios Realizados
- `requirements.txt`: Añadidas dependencias `pytrends` y `lxml`.
- `src/signals/satellite.py`: Nueva clase `SatelliteAnalyzer` que:
    - Descarga interés de búsqueda para activos crypto (mapeados por slug).
    - Implementa caching en memoria (4h) para evitar rate limits de Google (HTTP 429).
    - Calcula Z-score del interés actual vs media de 90 días.
    - Genera señales: -1.0 si Z > 2.0 (FOMO Extremo/Venta), 0.5 si Z < -1.5 (Apatía/Compra), 0.0 Neutral.
- `config.json`:
    - Añadida sección `satellite` con `fetch_interval_seconds` (14400s) y `z_score_threshold` (2.0).
    - Añadido peso `satellite` (0.1) a los regímenes `Uptrend`, `Downtrend`, `Sideways`.
- `src/main.py`: Integración de `SatelliteAnalyzer` en el ciclo de vida del bot (`__init__` y `_run_analysis_cycle`).
- `src/data/mexc_fetcher.py`, `src/data/macro_fetcher.py`: Restaurados archivos dummy necesarios para integridad de imports en tests.

### 🧪 Testing
- `pytest tests/signals/test_satellite.py`: Tests unitarios cubriendo éxito, fallos (empty data), lógica de Z-score y caching.
- `pytest tests/test_main.py`: Verificado que la inicialización del bot integra el nuevo componente sin errores (mockeado).

### ⚠️ Notas
- Google Trends es agresivo con el rate limiting. El intervalo de fetch por defecto es 4 horas por activo.
- Si la descarga falla, el sistema devuelve señal 0.0 (Neutral) y continua operando (Fail-safe).

### 🔗 Relacionado con
- Roadmap: Alternative Data ("The Satellite")
