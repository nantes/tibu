## Adaptive Vision Sense: Parameter Optimization

### 🎯 Objetivo
Hacer que el "Sentido de la Visión" (reconocimiento de patrones) sea adaptativo. En lugar de usar valores hardcoded (`window=5`, `tolerance=1%`), el sistema ahora evoluciona estos parámetros genéticamente según el régimen de mercado (ej. usar tolerancias más estrictas en rangos laterales, ventanas más amplias en tendencias).

### 📝 Cambios Realizados
- `src/signals/vision.py`: Refactorización para aceptar `window` y `tolerance` como argumentos.
- `src/backtesting/engine.py`: El motor de backtest ahora extrae y aplica estos parámetros desde la configuración optimizada.
- `src/learning/parameter_optimizer.py`: Añadidos `vision_window` (3-10) y `vision_tolerance` (0.5%-5%) al genoma del optimizador.
- `src/config/prompts.json`: El `Strategy Advisor` (LLM) ahora "sabe" sobre estos parámetros y puede sugerir rangos iniciales.

### 🧪 Testing
- **Unit Tests:** Se ejecutó `python -m pytest tests/signals/test_vision.py`. Se verificó que `test_head_and_shoulders` pasa correctamente con la tolerancia explícita, confirmando que la lógica de paso de parámetros funciona.
- **Verification:** Se confirmó que el cambio en el valor por defecto (0.02 -> 0.01) es intencional para endurecer la selección inicial antes de la optimización.

### ⚠️ Notas
- El valor por defecto de tolerancia para H&S cambió de 2% a 1% para alinearse con Double Top/Bottom y simplificar la optimización unificada.

### 🔗 Relacionado con
- Roadmap: "Curiosidad Voraz" & "Ambición Infinita" (Mejorar letalidad y adaptabilidad).
