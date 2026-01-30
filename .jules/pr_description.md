## feat: Implement Risk-Adjusted Scoring for Meta-Agent

### 🎯 Objetivo
Incorporar la métrica de `Max Drawdown` en la evaluación de desempeño de los agentes LLM dentro del `MetaAgent`. El objetivo es que el sistema priorice automáticamente modelos que demuestren mayor estabilidad y menor riesgo de capital, incluso si su Win Rate bruto es ligeramente inferior, alineándose con el principio de "Priorizar estabilidad".

### 📝 Cambios Realizados
- `src/learning/meta_agent.py`:
    - Se actualizó la fórmula de `score` en `evaluate_performance` para incluir un factor de penalización por riesgo: `risk_factor = max(0, 1 + max_drawdown)`.
    - Se modificó `optimize_roles` para comparar candidatos basándose en el `score` (ajustado por riesgo y volumen) en lugar de solo `win_rate`.
    - Se estableció un umbral de mejora de score de `0.05` para promociones.
- `tests/test_meta_agent.py`:
    - Se añadió el test `test_optimize_roles_prefers_lower_drawdown` para verificar que el sistema promueve un modelo "Seguro" (baja ganancia, bajo riesgo) sobre uno "Arriesgado" (alta ganancia, riesgo extremo).
    - Se actualizó `test_evaluate_performance` para verificar la existencia del campo `score`.

### 🧪 Testing
- Se ejecutaron los tests unitarios con `python3 -m unittest tests/test_meta_agent.py`.
- Resultado: 5 tests pasaron exitosamente, incluyendo el nuevo escenario de comparación de riesgo.

### ⚠️ Notas
- Los scores anteriores a este cambio podrían variar drásticamente debido a la inclusión del factor de drawdown (que es negativo).
- Se requiere que `pnl_percent` esté correctamente poblado en la base de datos (implementado en la iteración previa).

### 🔗 Relacionado con
- Roadmap: Incorporate Max Drawdown into the Meta-Agent scoring formula.
