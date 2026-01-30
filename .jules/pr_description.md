## Meta-Agent Risk Metrics: Implementación de Drawdown

### 🎯 Objetivo
Mejorar la capacidad de evaluación del Meta-Agent incorporando métricas de riesgo. Específicamente, se implementa el cálculo de **Max Drawdown** para cada agente/modelo, permitiendo distinguir entre estrategias rentables pero volátiles y estrategias consistentes.

### 📝 Cambios Realizados
- `src/database/manager.py`: Se actualizó el esquema de la base de datos para incluir `exit_price` y `pnl_percent` en la tabla `trade_log`. Se añadió lógica de migración automática.
- `src/trade_recorder/recorder.py`: Se actualizó `update_trade_outcome` para aceptar y guardar el precio de salida y el PnL porcentual.
- `src/broker/position_manager.py`: Se modificó la lógica de cierre de operaciones para calcular el PnL realizado (ajustando por dirección Long/Short) y enviarlo al registrador.
- `src/learning/meta_agent.py`: Se implementó el cálculo de Max Drawdown en `evaluate_performance`, simulando una curva de equidad basada en la secuencia de operaciones. Incluye fallback para operaciones históricas sin datos de PnL explícitos.

### 🧪 Testing
- Se añadió un nuevo caso de prueba `test_evaluate_performance_calculates_drawdown` en `tests/test_meta_agent.py`.
- El test verifica:
    - Cálculo correcto de Drawdown en una secuencia de operaciones mixtas (WIN/LOSS).
    - Funcionamiento correcto de la lógica de fallback para datos antiguos (asumiendo valores predeterminados para WIN/LOSS).

### ⚠️ Notas
- Requiere migración de base de datos (manejada automáticamente por `initialize_database`).

### 🔗 Relacionado con
- Roadmap: Adaptive Strategy Selection (Paso previo para selección basada en riesgo).
