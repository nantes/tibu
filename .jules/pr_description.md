## Adaptive Strategy Selection: Centralized Meta-Agent Optimization

### 🎯 Objetivo
Integrar la lógica de optimización de pesos de estrategia (Algoritmo Genético) dentro del `MetaAgent`, centralizando la inteligencia del sistema y eliminando scripts dispersos. Esto cumple con el item del Roadmap "Adaptive Strategy Selection".

### 📝 Cambios Realizados
- `src/learning/meta_agent.py`: Nuevo método `optimize_strategy` que encapsula la evolución genética de pesos por régimen.
- `src/main.py`: Reemplazo de llamadas a funciones sueltas por llamadas al `MetaAgent`.
- `src/learning/optimizer.py`: Archivo eliminado (lógica migrada).
- `tests/test_meta_agent.py`: Nuevos tests unitarios con mocking completo.

### 🧪 Testing
- `python3 tests/test_meta_agent.py`: Pasaron exitosamente (con fix de esquema DB).
- `python3 tests/test_main.py`: Pasaron exitosamente.

### 🔗 Relacionado con
- Roadmap: Adaptive Strategy Selection
