## Graphical Parameter Evolution Dashboard

### 🎯 Objetivo
Visualizar la evolución histórica de los parámetros de estrategia optimizados (ej. `rsi_len`, `sma_len`, `sl_atr_multiplier`) y su puntuación de estabilidad en el Dashboard. Esto permite a los operadores entender cómo el sistema se está adaptando a los diferentes regímenes de mercado a lo largo del tiempo.

### 📝 Cambios Realizados
- `src/database/manager.py`: Se añadió la tabla `strategy_parameter_history` y la función `save_strategy_parameters` para persistir cada ciclo de optimización.
- `src/learning/meta_agent.py`: Se integró el guardado en DB dentro del flujo de `optimize_strategy_parameters`.
- `src/dashboard/data.py`: Implementado `get_strategy_parameter_history` para recuperar y parsear el historial JSON.
- `src/dashboard/app.py`: Añadida la sección "Strategy Parameter Evolution" bajo "Agent Intelligence", con gráficos interactivos de Plotly.

### 🧪 Testing
- **Unit/Integration Tests:** `tests/learning/test_history_recording.py` verifica que los parámetros se guardan correctamente en la DB al ejecutar la optimización (mocked).
- **Frontend Verification:** Se utilizó un script de Playwright (`verify_dashboard.py`) para navegar al Dashboard local, seleccionar la nueva sección y tomar capturas de pantalla, confirmando que los gráficos se renderizan correctamente.

### ⚠️ Notas
- Requiere ejecutar migraciones de DB (automáticas al iniciar).

### 🔗 Relacionado con
- Roadmap: Graphical Parameter Evolution
