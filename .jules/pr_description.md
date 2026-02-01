## Adaptive Strategy Logic Selection (Whale/Abyssal Modes)

### 🎯 Objetivo
Expandir la capacidad del **Meta-Agent** para evolucionar la lógica de decisión de la estrategia `ConfluenceStrategy`, permitiendo que el sistema se adapte no solo mediante ajustes numéricos (parámetros) sino también mediante cambios cualitativos en su comportamiento (modos).

### 📝 Cambios Realizados
- `src/strategies/confluence.py`:
  - Se implementó `whale_event_reaction` (modos: `evade`, `ignore`) para controlar la reacción ante turbulencia de ballenas.
  - Se implementó `abyssal_vision_mode` (modos: `absolute_override`, `booster`, `off`) para refinar el impacto de la microestructura, reemplazando el interruptor binario `use_abyssal_override`.
  - Se aseguró la **compatibilidad hacia atrás** para configuraciones antiguas que usen `use_abyssal_override`.
- `src/learning/parameter_optimizer.py`:
  - Se actualizó el espacio de búsqueda del algoritmo genético (`param_ranges`) para incluir los nuevos parámetros categóricos.
- `tests/strategies/test_adaptive_logic.py`:
  - Se actualizaron los tests unitarios para verificar el comportamiento de los nuevos modos y la compatibilidad legacy.

### 🧪 Testing
- `tests/strategies/test_adaptive_logic.py`: Verificado que `abyssal_vision_mode='booster'` incrementa el score sin forzar la decisión, y que `whale_event_reaction='ignore'` permite operar durante alertas de ballenas.
- `tests/learning/test_parameter_optimizer.py`: Verificado que el optimizador inicializa correctamente poblaciones con los nuevos parámetros categóricos.

### ⚠️ Notas
- Los parámetros optimizados antiguos (`optimized_parameters` en `config.json`) seguirán funcionando gracias a la capa de compatibilidad, pero serán reemplazados por los nuevos parámetros categóricos en la próxima ejecución del ciclo de optimización.

### 🔗 Relacionado con
- Roadmap: Adaptive Strategy Selection (Logic)
