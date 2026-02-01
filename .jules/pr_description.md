## Implementación del Protocolo "Whale Shadowing"

### 🎯 Objetivo
Evolucionar el sistema de defensa contra ballenas. Anteriormente, el bot huía (Señal -2.0) ante cualquier signo de turbulencia (flujos masivos de entrada y salida simultáneos). El nuevo protocolo permite al tiburón "unirse a la manada ganadora" si un lado del flujo supera al otro por un ratio de 3:1, transformando una señal de pánico en una oportunidad de entrada cautelosa.

### 📝 Cambios Realizados
- `src/signals/whale_alert.py`:
    - Se añadió `shadow_threshold` (default 3.0) al constructor.
    - Se implementó la lógica de ratio dentro del bloque de detección de turbulencia.
    - Devuelve `0.5` (Bullish) o `-0.5` (Bearish) si el ratio se cumple, en lugar de `-2.0`.
- `tests/signals/test_whale_shadowing.py`: Nuevo archivo de tests cubriendo escenarios de Shadowing Bullish, Bearish y Evasión fallida (conflicto).
- `tests/signals/test_llm_analysis.py`: Corrección de deuda técnica (tests rotos por mocks incompletos).

### 🧪 Testing
- **Unit Testing:** Se verificó con `test_whale_shadowing.py` que la lógica de ratio funciona correctamente y respeta el umbral de turbulencia.
- **Regression Testing:** Se ejecutó `pytest tests/signals/` (44 tests pasados) asegurando que no se rompieron otras señales ni la detección de evasión original cuando no hay claro ganador.

### ⚠️ Notas
- El umbral de turbulencia por defecto es $10M USD.
- El ratio de shadowing por defecto es 3.0.

### 🔗 Relacionado con
- Roadmap: Ambición Infinita (Maximizar ganancias en situaciones de riesgo).
- Recent Fixes: Item #63.
