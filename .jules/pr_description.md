## feat(learning): parallelize strategy optimization (#163)

### 🎯 Objetivo
Acelerar drásticamente el proceso de optimización de estrategias (Algoritmo Genético) mediante la paralelización de las simulaciones de backtest, aprovechando todos los núcleos de la CPU disponibles.

### 📝 Cambios Realizados
- `src/learning/parameter_optimizer.py`: Implementada la evaluación de fitness en paralelo usando `concurrent.futures.ProcessPoolExecutor`. Se crean entornos aislados (directorios temporales) para cada individuo de la población.
- `src/backtesting/engine.py`: El método `run` ahora acepta `isolated_db_path` y `isolated_wallet_path` para redirigir la persistencia de datos durante simulaciones paralelas.
- `src/broker/simulation_broker.py`: El constructor ahora permite inyectar una ruta de archivo de wallet personalizada, desacoplando la simulación de la configuración global.
- `tests/learning/test_parallel_optimizer.py`: Nuevo test de integración que verifica la correcta ejecución paralela y la serialización de objetos.

### 🧪 Testing
- **Unit Tests:** Se actualizaron `tests/learning/test_parameter_optimizer.py` utilizando `ThreadPoolExecutor` como mock para validar la lógica sin overhead de multiprocesamiento.
- **Integration Test:** `tests/learning/test_parallel_optimizer.py` confirma que `StrategyParameterOptimizer` puede instanciar y ejecutar `BacktestEngine` en procesos separados sin errores de pickle.
- **Regression:** `tests/backtesting/test_engine.py` pasa correctamente, asegurando que el flujo normal no se vio afectado.

### ⚠️ Notas
- Los tests unitarios que usan `MagicMock` requieren que se parchee `ProcessPoolExecutor` para usar hilos en su lugar, ya que los mocks no son pickleables.

### 🔗 Relacionado con
- Performance Improvements
- Scalability
