## Santiment Batch Fetching Optimization

### 🎯 Objetivo
Reducir la latencia de red y el consumo de API en la arquitectura multi-activo implementando descargas por lotes (batch fetching) para métricas de Santiment. Anteriormente, el bot realizaba peticiones secuenciales por cada activo, lo que escalaba linealmente el tiempo de ciclo.

### 📝 Cambios Realizados
- `src/data_fetcher.py`:
  - Se implementó `get_batch_metrics(slugs)` que procesa listas de activos en chunks de 5.
  - Se utiliza una query GraphQL unificada con alias dinámicos (e.g., `ohlcv_0`, `sentiment_0`) para obtener OHLCV, sentimiento, flujos y datos de ballenas en una sola petición HTTP.
  - Se introdujo el helper `_execute_gql_with_retry` con decorador `@retry_with_backoff` para asegurar reintentos robustos a nivel de query.
  - Se refactorizó la lógica de parsing con `_parse_ohlcv`.
- `src/main.py`:
  - Se actualizó el bucle principal `run` para llamar a `get_batch_metrics` antes de iterar sobre los activos.
  - Se modificó `_run_analysis_cycle` para aceptar datos pre-descargados (`pre_fetched_data`), evitando llamadas redundantes a la API.
- `tests/test_data_fetcher.py`:
  - Se añadieron tests unitarios para validar la construcción de queries batch y el manejo de respuestas.

### 🧪 Testing
- `python3 -m unittest tests/test_data_fetcher.py`:
  - Verificado el éxito de la descarga batch con mocks de respuesta aliada.
  - Verificada la resiliencia ante fallos de conexión (reintentos y fallback a diccionario vacío).

### ⚠️ Notas
- El tamaño del lote (`BATCH_SIZE`) está hardcoded a 5 para balancear la complejidad de la query GraphQL y la estabilidad.
- Si un lote falla completamente tras reintentos, los activos de ese lote se saltarán en el ciclo de análisis (comportamiento seguro).

### 🔗 Relacionado con
- Technical Debt: Performance Scaling
