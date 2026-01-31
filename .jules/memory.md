# Memoria de Iteraciones

## Última Iteración: 2026-02-02 (8)
### Tarea elegida: Externalized LLM Prompts
### Razón de elección:
El usuario preguntó "¿Como viene lo de llm?". Aunque existían mejoras pendientes en eficiencia, la deuda técnica de tener prompts hardcoded en `llm_analysis.py` impedía el avance del roadmap "Adaptive Strategy Selection" (donde el agente podría optimizar sus propios prompts). Esta tarea mejora la arquitectura LLM y responde al interés del usuario.
### Cambios realizados:
- `src/config/prompts.json`: Creado archivo de configuración para almacenar templates de prompts.
- `src/config/manager.py`: Actualizado para cargar `prompts.json` y exponer `get_prompt()`.
- `src/signals/llm_analysis.py`: Refactorizado para usar `string.Template` y cargar prompts dinámicamente.
- `tests/config/test_prompts.py`: Añadido test para verificar carga de prompts.
- `tests/test_agentic_reasoning.py`: Actualizados mocks para soportar la nueva lógica de templates.
### Problemas encontrados:
- Los tests existentes fallaron inicialmente porque `ConfigManager.get_prompt` devolvía un Mock objeto, y `string.Template` requiere strings reales. Se solucionó actualizando el `side_effect` del mock en los tests.
- Necesidad de decidir entre `f-strings` y `Template`. Se eligió `Template` ($variable) para evitar conflictos con las llaves JSON en los prompts.
### Ideas para próximas iteraciones:
- **Async FAISS Updates:** Sigue pendiente como mejora de escalabilidad.
- **Dynamic Prompt Optimization:** Ahora que los prompts son configuración, implementar un mecanismo en `MetaAgent` para evolucionarlos/mutarlos.

---

## Última Iteración: 2026-02-02 (7)
### Tarea elegida: Database Index Optimization
### Razón de elección:
Identificada como Deuda Técnica necesaria para la escalabilidad. Tablas críticas como `trade_log` y `market_data` carecían de índices en columnas usadas frecuentemente (`timestamp`, `session_id`, `outcome`), lo que degradaría el rendimiento de `EchoAnalyzer` y el Dashboard a medida que crece el histórico.
### Cambios realizados:
- `src/database/manager.py`: Modificada `_create_tables` para añadir `CREATE INDEX IF NOT EXISTS` en `trade_log`, `market_data`, `trade_signatures` y `llm_analysis_logs`. Se aseguró que la creación de índices ocurra *después* de la migración de columnas para evitar errores de inicio.
- `tests/database/test_indices.py`: Creado nuevo test unitario para verificar la existencia de índices y la ejecución correcta de queries.
### Problemas encontrados:
- Inicialmente coloqué la creación de índices antes de la migración de columnas, lo que habría causado un fallo si una columna indexada aún no existía. Detectado en revisión y corregido moviendo el bloque al final.
- `pytest` no estaba instalado en el entorno de ejecución, se resolvió instalando dependencias.
### Ideas para próximas iteraciones:
- **Async FAISS Updates:** Mover la actualización de FAISS a un hilo separado.
- **Regime-Specific PnL:** Filtrar PnL por régimen en el Dashboard.

---

## Última Iteración: 2026-02-02 (6)
### Tarea elegida: EchoAnalyzer Efficiency Optimization
### Razón de elección:
Identificada como Deuda Técnica crítica en la iteración anterior y en `AGENTS.md`. `EchoAnalyzer.refresh_cache()` reconstruía el índice FAISS en cada ciclo para cada activo, lo que es ineficiente (O(N) * Assets). Refactorizarlo para actualizar solo cuando hay cambios reales en los trades mejora la escalabilidad del sistema.
### Cambios realizados:
- `src/broker/position_manager.py`: Modificada `check_and_update_trades` para retornar un booleano indicando si alguna operación cambió de estado (PENDING -> WIN/LOSS).
- `src/main.py`: Actualizada `_run_analysis_cycle` para capturar este retorno y ejecutar `self.echo_analyzer.refresh_cache()` condicionalmente.
- `tests/test_main.py`: Actualizados tests unitarios para verificar que la caché se refresca solo cuando debe y no cuando no hay cambios.
### Problemas encontrados:
- Ninguno significativo. La lógica fue sencilla y los tests confirmaron el comportamiento esperado.
### Ideas para próximas iteraciones:
- **Async FAISS Updates:** Si el índice crece mucho, mover `refresh_cache` a un hilo separado para no bloquear el ciclo principal incluso cuando hay actualizaciones.
- **Database Indexing:** Verificar índices en `trade_log` para optimizar la consulta de trades pendientes.

---

## Última Iteración: 2026-02-02 (5)
### Tarea elegida: System Health Monitoring (Observability)
### Razón de elección:
Mejora propia para incrementar la robustez y capacidad de diagnóstico del sistema. Visualizar métricas internas (CPU, Memoria, Tiempos de Ciclo) es fundamental para detectar cuellos de botella y problemas de escalabilidad a medida que el sistema crece.
### Cambios realizados:
- `src/database/manager.py`: Creada tabla `system_metrics` e implementada función `save_system_metrics`.
- `src/utils/performance_monitor.py`: Modificado para persistir métricas automáticamente en DB.
- `src/dashboard/data.py`: Añadida función `get_system_metrics`.
- `src/dashboard/app.py`: Añadida página "System Health" con gráficos de recursos y duración de ciclos.
- `tests/dashboard/test_system_health.py`: Creado y verificado el flujo de backend.
### Problemas encontrados:
- Dependencias faltantes (`pytest`, `pandas`) en el entorno de ejecución de tests. Se resolvió reinstalando `requirements.txt`.
### Ideas para próximas iteraciones:
- **Alertas de Salud:** Configurar alertas de Telegram si el uso de Memoria supera un umbral crítico.
- **EchoAnalyzer Refactor:** Optimizar `EchoAnalyzer` para evitar reconstruir el índice FAISS en cada ciclo (detectado como deuda técnica).

---

## Última Iteración: 2026-02-02 (4)
### Tarea elegida: Annotated Tooltips for Event Markers
### Razón de elección:
Sugerida en la memoria anterior. Mejora drásticamente la utilidad del gráfico de correlación de parámetros, permitiendo ver qué cambió exactamente en cada evento de optimización sin tener que consultar logs o bases de datos.
### Cambios realizados:
- `src/dashboard/charts.py`: Actualizado `create_parameter_pnl_correlation_chart` para aceptar `param_cols` e implementar lógica de generación de tooltips con diffs.
- `src/dashboard/app.py`: Actualizado para pasar la lista de columnas de parámetros a la función de gráfico.
- `tests/dashboard/test_charts.py`: Añadido test unitario `test_chart_hover_text_annotations` verificando la generación correcta de texto.
### Problemas encontrados:
- Problemas recurrentes con `pytest` no encontrando módulos instalados (`pandas`). Se resolvió usando `python3 -m pytest` y asegurando que las dependencias estén instaladas en el entorno correcto.
### Ideas para próximas iteraciones:
- **Regime-Specific PnL:** Filtrar la curva de PnL para mostrar solo el rendimiento obtenido durante un régimen específico.
- **Interactive Drill-down:** Permitir hacer clic en un evento para ver un detalle completo de la optimización (ej. métricas de backtest que llevaron a esa decisión).

---

## Última Iteración: 2026-02-02 (3)
### Tarea elegida: Event Markers on PnL Charts
### Razón de elección:
Continuación directa de la tarea anterior para mejorar la observabilidad. Visualizar exactamente cuándo ocurren las optimizaciones sobre la curva de PnL ayuda a entender la causalidad ("¿El cambio de parámetros mejoró el rendimiento?").
### Cambios realizados:
- `src/dashboard/charts.py`: Creado módulo para centralizar lógica de gráficos Plotly. Implementada función `create_parameter_pnl_correlation_chart`.
- `src/dashboard/app.py`: Refactorizado para usar el nuevo módulo `charts.py`, limpiando el código principal.
- `tests/dashboard/test_charts.py`: Añadidos tests unitarios para verificar la creación de gráficos y la presencia de líneas verticales (marcadores).
- `scripts/setup_dummy_dashboard_data.py`: Creado script para generar datos dummy y facilitar la verificación visual.
### Problemas encontrados:
- Error inicial de `ModuleNotFoundError: No module named 'pandas'` al ejecutar `pytest` directamente. Se resolvió usando `python3 -m pytest` para asegurar el uso del entorno correcto.
- Desafíos con Playwright para interactuar con la navegación de Streamlit (selectbox vs links). Se resolvió ajustando los selectores.
### Ideas para próximas iteraciones:
- **Regime-Specific PnL:** Filtrar la curva de PnL para mostrar solo el rendimiento obtenido durante un régimen específico.
- **Annotated Tooltips:** Mejorar los tooltips de los marcadores de eventos para mostrar qué parámetros cambiaron y en cuánto (diff).

---

## Última Iteración: 2026-02-02 (2)
### Tarea elegida: Parameter vs PnL Correlation
### Razón de elección:
Sugerida en la memoria anterior y alineada con mejorar la observabilidad del sistema adaptativo. Visualizar cómo los cambios en los parámetros afectan la rentabilidad es clave para confiar en el "meta-learning".
### Cambios realizados:
- `src/dashboard/data.py`: Añadida función `get_cumulative_pnl_history` para calcular PnL acumulado y curva de equidad desde el `trade_log`.
- `src/dashboard/app.py`: Añadido gráfico de doble eje (Dual Axis) usando `plotly.graph_objects` en la sección "Strategy Parameter Evolution". Permite superponer cualquier parámetro (ej. `rsi_len`) con la curva de PnL acumulado.
- `tests/dashboard/test_pnl_correlation.py`: Creado test de integración para verificar el cálculo de PnL y manejo de trades pendientes/perdidos.
### Problemas encontrados:
- El entorno de pruebas inicial no tenía `pandas` instalado, se resolvió reinstalando `requirements.txt`.
- La verificación frontend requirió crear una base de datos dummy temporal para renderizar los gráficos, ya que no había datos reales.
### Ideas para próximas iteraciones:
- **Event Markers on Charts:** Añadir marcadores en el gráfico de PnL que indiquen exactamente cuándo ocurrieron una re-optimización.
- **Regime-Specific PnL:** Filtrar la curva de PnL para mostrar solo el rendimiento obtenido durante un régimen específico (actualmente es global).

---

## Última Iteración: 2026-02-02
### Tarea elegida: Graphical Parameter Evolution
### Razón de elección:
Mejorar la observabilidad de la adaptación del sistema. El roadmap sugería visualizar cómo evolucionan los parámetros en el tiempo, lo cual es vital para entender si el bot está "aprendiendo" o si los parámetros son inestables.
### Cambios realizados:
- `src/database/manager.py`: Añadida tabla `strategy_parameter_history` y función `save_strategy_parameters`.
- `src/learning/meta_agent.py`: Actualizado `optimize_strategy_parameters` para guardar historial en DB.
- `src/dashboard/data.py`: Añadido `get_strategy_parameter_history` para recuperar datos.
- `src/dashboard/app.py`: Añadida sección "Strategy Parameter Evolution" con gráficos de parámetros y score de estabilidad usando Plotly.
- `tests/learning/test_history_recording.py`: Añadido test unitario e integración para verificar el guardado de historial.
### Problemas encontrados:
- Falta de `pandas` en el entorno de pruebas inicial, resuelto instalando dependencias.
- Dificultad para visualizar el Dashboard en entorno headless, resuelto usando Playwright para tomar capturas de pantalla de verificación.
### Ideas para próximas iteraciones:
- Alerting on Parameter Drift: Notificar si un parámetro cambia drásticamente en poco tiempo.
- Correlación de Parámetros con PnL: Superponer la curva de PnL con los cambios de parámetros para ver causalidad.

---

## Última Iteración: 2026-01-31
### Tarea elegida: Adaptive Optimization of Risk & Volatility (Parameters)
### Razón de elección:
Seguí la sugerencia en la memoria ("Expand adaptive optimization to other 'hard' parameters") y el Roadmap. Permitir que el sistema optimice sus umbrales de riesgo (ATR Multipliers) y volatilidad es crucial para la adaptabilidad en diferentes regímenes de mercado.
### Cambios realizados:
- `src/learning/parameter_optimizer.py`: Refactorizado para soportar parámetros de punto flotante (inicialización y mutación). Añadidos `volatility_min/max_threshold` y `sl/tp_atr_multiplier` al espacio de búsqueda.
- `src/backtesting/engine.py`: Eliminados valores hardcoded de volatilidad. Implementada la lógica para sobreescribir umbrales de volatilidad y multiplicadores de ATR usando `optimized_params`.
- `src/main.py`: Actualizado `_run_analysis_cycle` y `_execute_trade` para inyectar y usar los parámetros optimizados en la ejecución en vivo.
- `tests/learning/test_optimizer_floats.py`: Creado test para verificar lógica de optimización de floats.
- `tests/backtesting/test_engine_overrides.py`: Creado test para verificar overrides en backtest.
### Problemas encontrados:
- El test de overrides en backtesting falló inicialmente porque el mock de `calculate_position_size` no devolvía un valor comparable. Corregido ajustando el mock.
### Ideas para próximas iteraciones:
- Visualizar gráficamente la evolución histórica de estos parámetros en el Dashboard.
- Añadir tests end-to-end que verifiquen que un cambio en los parámetros realmente impacta en el PnL en vivo (más complejo).

---
