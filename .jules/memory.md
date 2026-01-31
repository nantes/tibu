# Memoria de Iteraciones

## Última Iteración: 2026-02-01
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

## Última Iteración: 2026-01-31
### Tarea elegida: Visualize Active Strategy Parameters per Regime in Dashboard
### Razón de elección:
Mejorar la observabilidad del sistema adaptativo. El Dashboard anterior solo mostraba los parámetros si habían sido optimizados, pero no mostraba los valores por defecto que el bot usa realmente cuando no hay optimización o cuando esta es parcial. Esto dificultaba saber qué lógica exacta estaba ejecutando el bot.
### Cambios realizados:
- `src/dashboard/app.py`: Refactoricé la sección "Agent Intelligence" para calcular y mostrar una tabla con los parámetros fusionados (Hardcoded Defaults + Config Defaults + Optimized Overrides) para cada régimen.
### Problemas encontrados:
- Falta de dependencias en el entorno (`pytest`), resuelto instalando `requirements.txt`.
### Ideas para próximas iteraciones:
- Añadir visualización gráfica de la evolución de estos parámetros en el tiempo.
- Permitir la edición manual de estos parámetros desde el Dashboard (requiere autenticación/seguridad).

---
