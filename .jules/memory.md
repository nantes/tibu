# Memoria de Iteraciones

## Última Iteración: 2026-01-31 (2)
### Tarea elegida: Visualización de Estabilidad de Estrategia en Dashboard
### Razón de elección: Mejora propia sugerida en memoria para aumentar la observabilidad del sistema de aprendizaje.
### Cambios realizados:
- `src/learning/parameter_optimizer.py`: Modificado para retornar fitness score.
- `src/learning/meta_agent.py`: Modificado para persistir el score en `config.json`.
- `src/dashboard/app.py`: Añadida sección de visualización de estabilidad.
- `requirements.txt`: Añadidas dependencias de dashboard (`streamlit`, `plotly`).
### Problemas encontrados:
- Falta de dependencias en el entorno (`streamlit`, `pytest`, `pandas`). Se instalaron y añadieron a `requirements.txt`.
- Dificultad para verificar cambios de frontend (Streamlit) en entorno headless. Se resolvió usando un script de Playwright con selectores relajados.
### Ideas para próximas iteraciones:
- Implementar alertas en el Dashboard cuando la estabilidad caiga por debajo de un umbral.
- Hacer configurable el periodo de re-optimización desde el Dashboard.

---

## Última Iteración: 2024-05-25
### Tarea elegida: Stability-Adjusted Fitness for Genetic Optimizer
### Razón de elección: Mejora sugerida en memoria ("Añadir métricas de estabilidad") y priorización de robustez sobre features. Reduce el riesgo de sobreajuste (overfitting).
### Cambios realizados:
- `src/backtesting/engine.py`: Se añadió soporte para `start_date` y `end_date` en `run` para permitir simulaciones en ventanas de tiempo específicas.
- `src/learning/parameter_optimizer.py`: Se implementó K-Fold Block Cross-Validation en `_evaluate_fitness`. Ahora calcula la media y desviación estándar de los resultados a través de los folds y aplica una penalización por inestabilidad.
- `tests/learning/test_stability.py`: Nuevo test para verificar que las estrategias estables obtienen mejor puntuación que las inestables.
- `tests/backtesting/test_engine.py`: Tests actualizados para validar el filtrado de fechas.
### Problemas encontrados:
- Regresión en `tests/learning/test_integration_genetic.py` debido a que el mock del DataFrame no tenía `__len__` ni `empty` configurados correctamente para la nueva lógica de folds. Se solucionó configurando el mock adecuadamente.
- El test de `test_overrides` en `test_engine.py` fallaba porque la configuración real (`config.json`) contenía valores para el régimen de prueba; se corrigió apuntando a un régimen inexistente.
### Ideas para próximas iteraciones:
- Visualizar la métrica de estabilidad en el Dashboard (Agent Intelligence).
- Hacer configurable el número de folds (`n_folds`) desde `config.json`.

---

## Última Iteración: 2024-05-24
### Tarea elegida: Integración del Oráculo en el Dashboard
### Razón de elección: Continuación natural de la implementación del Oráculo. Permite una interacción mucho más rica y accesible con el sistema a través de la interfaz visual existente.
### Cambios realizados:
- `src/dashboard/app.py`: Se añadió una nueva página "Oracle" con una interfaz de chat (Streamlit Chat UI) que mantiene el historial de la sesión.
- `src/oracle/tiburon_oracle.py`: Se añadió el método `_get_recent_llm_logs` y se incluyó en el contexto del prompt, permitiendo al Oráculo responder preguntas sobre el razonamiento interno de los agentes (Risk/Growth/Portfolio).
- `tests/oracle/test_tiburon_oracle.py`: Se actualizaron los mocks y se añadió un test para la nueva funcionalidad de logs.
### Problemas encontrados:
- Ninguno significativo. La aplicación de parches en `app.py` requirió cuidado para asegurar que las importaciones y la lógica de navegación se insertaran correctamente.
### Ideas para próximas iteraciones:
- Añadir gráficos interactivos generados por el Oráculo (Text-to-Chart).
- Implementar "streaming" de respuestas para una sensación más conversacional.

---

## Última Iteración: 2024-05-24
### Tarea elegida: Tiburon Oracle Persona (Alma del Tiburón)
### Razón de elección: Solicitud explícita del usuario para dar "alma" y personalidad de tiburón (odio a perder dinero, acumulación) al Oráculo.
### Cambios realizados:
- `src/oracle/tiburon_oracle.py`: Se modificó el prompt del método `ask` para inyectar la persona "TIBURÓN-01".
### Problemas encontrados:
- Ninguno bloqueante. Un falso negativo en el script de verificación manual por sensibilidad a mayúsculas/minúsculas ("Money is blood" vs "money is blood").
### Ideas para próximas iteraciones:
- Refinar la personalidad basándose en feedback de uso real.
- Permitir que la personalidad evolucione según el rendimiento (más arrogante si gana, más analítico si pierde).

---

## Última Iteración: 2024-05-23 (3)
### Tarea elegida: Implementación de tests de integración para el Optimizador Genético
### Razón de elección: Se identificó en la iteración anterior como una mejora necesaria ("Implementar tests de integración reales con datos simulados") para asegurar que el algoritmo genético converge y se integra correctamente con el motor de backtest.
### Cambios realizados:
- `tests/learning/test_integration_genetic.py`: Se creó un nuevo archivo de tests que incluye:
    - `test_full_optimization_cycle`: Valida que el `StrategyParameterOptimizer` ejecuta un ciclo completo con `BacktestEngine` usando datos sintéticos y retorna parámetros válidos.
    - `test_optimizer_mechanics`: Valida (vía mocking parcial) que la lógica de selección del optimizador prefiere individuos con mayor fitness.
### Problemas encontrados:
- Error inicial de `ModuleNotFoundError: No module named 'pandas'` al ejecutar `pytest` directamente. Se resolvió usando `python -m pytest`, lo que sugiere un problema de configuración de rutas en el ejecutable `pytest` del entorno, aunque las dependencias estaban instaladas correctamente.
### Ideas para próximas iteraciones:
- Implementar validación cruzada (Cross-Validation) en el optimizador para reducir el sobreajuste (overfitting).
- Añadir métricas de "estabilidad" al reporte de optimización (ej. desviación estándar de los resultados en múltiples ejecuciones).

---
# Memoria de Iteraciones

## Última Iteración: 2024-05-23 (2)
### Tarea elegida: Expansión de Tests de MetaAgent (Integración de optimización de parámetros)
### Razón de elección: Se identificó como una mejora necesaria en la iteración anterior para asegurar la robustez de la nueva funcionalidad de optimización de parámetros.
### Cambios realizados:
- `tests/test_meta_agent.py`: Se añadió el caso de prueba `test_optimize_strategy_parameters`.
### Problemas encontrados:
- Falta de dependencias en el entorno de ejecución de tests (`pandas`), solucionado instalando `requirements.txt`.
### Ideas para próximas iteraciones:
- Implementar tests de integración reales con datos simulados (no solo mocks) para validar la convergencia del algoritmo genético.

---
## Última Iteración: 2024-05-23
### Tarea elegida: Corrección de lógica de optimización de parámetros de estrategia
### Razón de elección: La funcionalidad de optimización de parámetros recién implementada (Fix #55) tenía un error lógico donde los parámetros no se aplicaban correctamente durante el backtest debido a una discordancia en la estructura de datos entre el optimizador y el gestor de configuración.
### Cambios realizados:
- `src/backtesting/engine.py`: Se corrigió `BacktestConfigManager.get_optimized_parameters` para implementar correctamente el fallback a la configuración real cuando el régimen solicitado no está en los overrides.
- `src/learning/parameter_optimizer.py`: Se actualizó `StrategyParameterOptimizer` para envolver los parámetros optimizados en un diccionario con clave de régimen (e.g. `{'Uptrend': params}`) antes de pasarlos al `BacktestEngine`, alineándose con lo que espera `ConfigManager`.
- `tests/learning/test_parameter_optimizer.py`: Se actualizó para verificar que se pasa la estructura correcta a `run`.
- `tests/backtesting/test_config_fallback.py`: Se creó un nuevo test para verificar explícitamente la lógica de fallback de configuración.
### Problemas encontrados:
- Inicialmente los tests fallaban por falta de dependencias (`pandas`) en el entorno de ejecución, se solucionó instalándolas.
### Ideas para próximas iteraciones:
- Expandir la cobertura de tests del `MetaAgent` para simular un ciclo completo de optimización de principio a fin.

## Última Iteración: 2026-01-31
### Tarea elegida: Tiburon Oracle (Mejoras Propias/Roadmap)
### Razón de elección: Solicitud explícita del usuario de implementar una interfaz de consulta en lenguaje natural ("precisión quirúrgica").
### Cambios realizados:
- **src/oracle/tiburon_oracle.py**: Implementada la clase `TiburonOracle` que orquesta consultas a la base de datos y al LLM.
- **src/scripts/ask_oracle.py**: CLI para interactuar con el Oráculo.
- **tests/oracle/test_tiburon_oracle.py**: Tests unitarios para la nueva funcionalidad.
- **AGENTS.md**: Actualizado Roadmap y Recent Fixes.
### Problemas encontrados:
- `ModuleNotFoundError: No module named 'pandas'` al correr pytest. Se resolvió usando `python -m pytest`.
### Ideas para próximas iteraciones:
- Integrar el Oráculo en el Dashboard de Streamlit.
- Permitir consultas sobre logs de análisis LLM pasados.
