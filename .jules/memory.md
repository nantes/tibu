# Memoria de Iteraciones

## Última Iteración: 2024-05-23
### Tarea elegida: Meta-Agent Optimization (Provider Awareness & Scoring)
### Razón de elección: Se identificó un bug lógico en `MetaAgent` donde no se consideraba el cambio de proveedor si el nombre del modelo era el mismo. Además, se buscó mejorar la estabilidad del sistema favoreciendo modelos con más historial.
### Cambios realizados:
- `src/learning/meta_agent.py`: Se corrigió la lógica de comparación en `optimize_roles` para incluir el proveedor. Se implementó un "Robustness Score" en `evaluate_performance`.
- `tests/test_meta_agent.py`: Se añadió un test case `test_optimize_roles_switches_provider_same_model_name`.
### Problemas encontrados:
- El entorno de pruebas carecía de dependencias (`pandas`, `pandas_ta`, etc.). Se resolvieron instalando requirements.
### Ideas para próximas iteraciones:
- Implementar métricas de riesgo (Drawdown) en la evaluación de agentes del Meta-Agent, no solo Win Rate.

---
