# Memoria de Iteraciones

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

## Última Iteración: 2024-05-24
### Tarea elegida: Configurable Timeframe Alignment (Optimization)
### Razón de elección:
Detecté deuda técnica en `ConfluenceStrategy` donde los umbrales de alineación temporal (RSI secundario) estaban hardcoded (70/30). Además, descubrí que los parámetros optimizados por `StrategyParameterOptimizer` no se estaban inyectando correctamente en la estrategia durante la ejecución en vivo ni en el backtesting, lo que hacía inútil la optimización adaptativa.
### Cambios realizados:
- `src/strategies/confluence.py`: Actualicé `__init__` y `_check_timeframe_alignment` para aceptar y usar `secondary_rsi_overbought` y `secondary_rsi_oversold` configurables.
- `src/learning/parameter_optimizer.py`: Añadí los nuevos parámetros al espacio de búsqueda del algoritmo genético.
- `src/backtesting/engine.py`: Modifiqué `run` para fusionar los parámetros optimizados con la configuración de la estrategia antes de instanciarla.
- `src/main.py`: Modifiqué `_run_analysis_cycle` para recuperar los parámetros optimizados del `ConfigManager` e inyectarlos tanto en `get_technical_signal` como en la instanciación de la estrategia.
- `tests/backtesting/test_parameter_injection.py`: Creé un test específico para verificar que la estrategia respeta los nuevos umbrales.
### Problemas encontrados:
- La falta de dependencias (`pytest`, `pandas`, etc.) en el entorno inicial requirió instalación.
- Confirmación de que `BacktestEngine` y `TiburonBot` no estaban propagando los parámetros optimizados correctamente.
### Ideas para próximas iteraciones:
- Expandir la optimización adaptativa a otros parámetros "duros" en el sistema (ej. umbrales de volatilidad, multiplicadores de ATR).
- Visualizar en el Dashboard qué parámetros específicos están activos para cada régimen.

---
