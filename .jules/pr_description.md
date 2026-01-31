## Visualize Effective Strategy Parameters in Dashboard

### 🎯 Objetivo
Mejorar la observabilidad del Dashboard permitiendo a los operadores humanos ver **exactamente** qué parámetros de estrategia (RSI length, SMA length, umbrales, etc.) están activos para cada régimen de mercado (Uptrend, Downtrend, Sideways), independientemente de si provienen de valores por defecto del código, configuración manual o optimización genética.

### 📝 Cambios Realizados
- `src/dashboard/app.py`: Se refactorizó la lógica de visualización en la sección "Agent Intelligence".
    - Se definieron los valores por defecto del código (`DEFAULT_STRATEGY_PARAMS`) que coinciden con `src/signals/technical.py` y `src/strategies/confluence.py`.
    - Se implementó una lógica de fusión: Defaults Código -> Defaults Config -> Overrides Optimizados.
    - Se muestra ahora una tabla completa con los valores efectivos en lugar de solo mostrar overrides o nada.

### 🧪 Testing
- `python -m pytest tests/dashboard/`: Verificado que no hay regresiones en la lógica del dashboard.
- Syntax Check: Verificado que `src/dashboard/app.py` es válido y puede importarse.

### 🔗 Relacionado con
- Roadmap: Mejora de observabilidad y transparencia del Meta-Agent.
