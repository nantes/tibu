## Implementación de Optimización con Algoritmos Genéticos (GeneticOptimizer)

### 🎯 Objetivo
Reemplazar la heurística simple de ajuste de pesos (que solo miraba tasas de éxito locales) por un **Algoritmo Genético (GA)** robusto. El objetivo es permitir que el sistema evolucione sus pesos de estrategia globalmente para maximizar las ganancias y minimizar las pérdidas basándose en el historial de operaciones, adaptándose dinámicamente a cada régimen de mercado (Uptrend, Downtrend, Sideways).

### 📝 Cambios Realizados
- `src/learning/genetic.py`: Implementación nueva de la clase `GeneticOptimizer`. Incluye:
    - Población inicial sembrada con los pesos actuales.
    - Mutación, Cruce y Selección por Torneo.
    - Función de Fitness que simula decisiones de trading usando señales históricas del `trade_log`.
- `src/learning/optimizer.py`: Se refactorizó `adjust_weights` para instanciar y ejecutar `GeneticOptimizer` en lugar de la lógica condicional simple. Se ajustaron los parámetros (50 generaciones, 30 individuos, rango de mutación 1.0) para asegurar convergencia.
- `tests/learning/test_optimizer.py`: Se actualizó el test para usar un dataset sintético más grande (20 trades por régimen) que permite al GA encontrar la solución óptima (favorecer Technical en Uptrend, Sentiment en Sideways).
- `tests/test_genetic_optimizer.py`: Nuevo test unitario para verificar la lógica interna del GA.
- `tests/sentiment/test_analyzer.py`: Corrección de bug en mocks (DataFrame vacío causaba KeyError).
- `src/data/mexc_fetcher.py` & `src/data/macro_fetcher.py`: Restauración de archivos dummy para solucionar errores de importación en CI.

### 🧪 Testing
- Se ejecutó `pytest tests/learning/test_optimizer.py` verificando que el GA ajusta correctamente los pesos según el régimen simulado.
- Se ejecutó `pytest tests/test_genetic_optimizer.py` para validar la mejora de fitness.
- Se ejecutó la suite completa `pytest tests/` pasando 104 tests (todos verdes).

### ⚠️ Notas
- El proceso de optimización ahora es estocástico, aunque con suficientes generaciones y elitismo es altamente confiable.
- Requiere al menos 5 trades (configurable) en un régimen para activarse, aunque se recomienda más data para resultados óptimos.

### 🔗 Relacionado con
- Roadmap: Auto-Optimization (Genetic Algorithm).
- Fixes: Restauración de archivos dummy faltantes.
