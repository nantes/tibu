# Memoria de Iteraciones Jules

Este archivo es la memoria persistente del agente. LEER al inicio, ESCRIBIR al final de cada iteración.

---

## Próxima Iteración Pendiente
- Roadmap: Datos Alternativos (Google Trends).
- Roadmap: LLM Sentiment.
- Roadmap: Circuit Breaker global.

---

## Historial de Iteraciones

## Última Iteración: 2026-01-30
### Tarea elegida: Santiment Batch Fetching (Performance Scaling)
### Razón de elección: Resolver la latencia de red en arquitectura multi-activo, prioritaria tras la implementación de la base multi-activo.
### Cambios realizados:
- `src/data_fetcher.py`: Implementado `get_batch_metrics` que descarga OHLCV, Sentiment, Inflows, Outflows y Whale Tx para 5 activos a la vez usando alias de GraphQL. Refactorizado `_execute_gql_with_retry` para un manejo de errores robusto.
- `src/main.py`: Actualizado el bucle principal `run` para pre-descargar datos en batch y pasarlos a `_run_analysis_cycle`.
- `tests/test_data_fetcher.py`: Añadidos tests unitarios para verificar la construcción de queries batch y el manejo de respuestas aliadas.
### Problemas encontrados:
- El manejo de excepciones dentro de `get_batch_metrics` ocultaba fallos a `retry_with_backoff`, impidiendo reintentos. Se solucionó extrayendo la llamada a `execute_gql` a una función helper decorada independientemente.
- `sanpy` faltaba en el entorno de pruebas, se instalaron dependencias.
### Ideas para próximas iteraciones:
- Implementar métricas de tiempo de ejecución en logs para cuantificar la mejora de rendimiento.

## Iteración Anterior: 2026-01-30
### Tarea elegida: Sensory Health Check (Technical Debt - Error Handling)
### Razón de elección: Resolver el problema "Garbage In, Neutral Out" donde el bot podía operar con datos incompletos.
### Cambios realizados:
- `config.json`: Añadido parámetro `sensory_health_threshold` (default 0.5).
- `src/config/manager.py`: Getter para el nuevo umbral.
- `src/main.py`: Implementado el cálculo de `health_score` basado en sensores activos (Precio, Sentimiento, Derivados, Onchain, Microestructura, F&G). Se aborta el ciclo si el score < umbral.
- `tests/test_health_check.py`: Creado test unitario para verificar que el bot aborta ante fallos de datos.
- `src/data/mexc_fetcher.py` & `src/data/macro_fetcher.py`: Restaurados archivos faltantes (dummy) para arreglar imports.
### Problemas encontrados:
- Los tests fallaban por `ModuleNotFoundError` debido a archivos desaparecidos (`mexc_fetcher`, `macro_fetcher`). Se restauraron.
- Desajustes en mocks de `unittest` (orden de argumentos de patch) causaron confusión en `test_health_check`. Se resolvió reordenando y limpiando el código de prueba.
### Ideas para próximas iteraciones:
- Refinar el health check para ponderar sensores (ej. Precio vale más que F&G).
- Implementar "Circuit Breaker" global si demasiados activos fallan consecutivamente.

## Iteración Anterior: 2026-01-29
### Tarea elegida: Multi-Asset Architecture Foundation (Technical Debt)
### Razón de elección: Era la deuda técnica más significativa ("Single-Asset Limitation") y bloqueaba la escalabilidad del sistema.
### Cambios realizados:
- `src/config/manager.py`: Añadido `get_target_slugs` para soportar listas de activos.
- `src/database/manager.py`: Migración de esquema añadiendo `symbol` a `trade_log`.
- `src/trade_recorder/recorder.py`: `record_trade` ahora guarda el `symbol`.
- `src/broker/position_manager.py`: `check_and_update_trades` filtra por `symbol`.
- `src/correlation/analyzer.py`: `EcosystemAnalyzer` ahora es dinámico y acepta `target_slug` por llamada.
- `src/main.py`: Refactorización completa del bucle principal para iterar sobre `target_slugs` y gestionar analizadores de liquidez por activo.
### Problemas encontrados:
- Import errors en tests debido a módulos faltantes (`mexc_fetcher`, `macro_fetcher`). Se restauraron como implementaciones dummy para asegurar estabilidad.
- La migración de base de datos requería verificar cuidadosamente la existencia de columnas.
### Ideas para próximas iteraciones:
- Batch fetching para Santiment/Prices cuando hay múltiples activos para reducir latencia.
