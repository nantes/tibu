## feat(learning): implement memoization for strategy optimizer

### 🎯 Objetivo
Mejorar la eficiencia del proceso de optimización de estrategias (algoritmo genético) evitando la re-evaluación costosa de combinaciones de parámetros idénticas que ya han sido simuladas en la misma sesión. Esto es común debido al elitismo y la convergencia de la población.

### 📝 Cambios Realizados
- `src/learning/parameter_optimizer.py`: Se implementó un diccionario `self.fitness_cache` en el método `optimize`. Antes de enviar un trabajo al `ProcessPoolExecutor`, se verifica si la configuración de parámetros ya existe en la caché. Si es así, se reutiliza el puntaje de fitness calculado previamente.
- `tests/learning/test_parameter_optimizer.py`: Se añadió `test_caching_mechanism` para verificar que, dado un escenario con duplicados garantizados (clones sin mutación), el número de llamadas a la función de evaluación es igual al número de individuos únicos, no al total de la población.

### 🧪 Testing
- Se ejecutó `python -m pytest tests/learning/test_parameter_optimizer.py` y se verificó que los 6 tests pasaron, incluyendo el nuevo test de caché.

### ⚠️ Notas
- La caché es efímera y vive solo durante la ejecución de una llamada a `optimize(regime)`. Se limpia al inicio de cada llamada para evitar usar resultados obsoletos si los datos de mercado cambian entre ejecuciones.

### 🔗 Relacionado con
- Technical Debt: No aplica
- Roadmap: Mejora de eficiencia (Self-Improvement)
