## fix: Meta-Agent Provider Awareness & Scoring Improvement

### 🎯 Objetivo
Corregir un defecto lógico en `MetaAgent` que impedía cambiar de proveedor de LLM si el nombre del modelo coincidía (ej. `ollama/llama3` vs `groq/llama3`) y mejorar la robustez de la selección de agentes penalizando el bajo volumen de muestras.

### 📝 Cambios Realizados
- `src/learning/meta_agent.py`:
    - Actualizada la condición de promoción en `optimize_roles` para verificar `(provider != current) OR (model != current)`.
    - Implementado cálculo de puntuación amortiguada: `score = win_rate * (1 - 1 / (total_trades + 1))`.
- `tests/test_meta_agent.py`:
    - Añadido test `test_optimize_roles_switches_provider_same_model_name` que valida el cambio de proveedor con mismo nombre de modelo.

### 🧪 Testing
- Se ejecutó `python -m unittest tests/test_meta_agent.py`.
- Pasaron los 3 tests, incluyendo el nuevo caso de prueba y la validación de regresión.

### ⚠️ Notas
- Este cambio hace que el Meta-Agent sea más "conservador" al principio (necesita más volumen para confiar en un alto Win Rate), lo cual alinea con la directiva "Prioritize stability".

### 🔗 Relacionado con
- Mejoras propias (Robustez y corrección de bugs).
