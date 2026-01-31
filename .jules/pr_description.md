## System Health Monitoring Dashboard (Observability)

### 🎯 Objetivo
Mejorar la capacidad de diagnóstico y observabilidad de TIBURÓN-01 mediante la recolección, persistencia y visualización de métricas de rendimiento del sistema (CPU, Memoria, Tiempos de Ciclo). Esto permite al arquitecto detectar cuellos de botella de rendimiento y problemas de escalabilidad a medida que aumenta el número de activos monitoreados.

### 📝 Cambios Realizados
- `src/database/manager.py`: Se añadió la tabla `system_metrics` y la función `save_system_metrics` para persistir datos de telemetría.
- `src/utils/performance_monitor.py`: Se actualizó `PerformanceMonitor` para guardar automáticamente las métricas en la base de datos al finalizar un temporizador, integrándose sin problemas en el bucle principal existente.
- `src/dashboard/data.py`: Se implementó `get_system_metrics` para recuperar el historial de rendimiento.
- `src/dashboard/app.py`: Se añadió una nueva página "System Health" al Dashboard de Streamlit. Incluye:
    - Tarjetas KPI con uso actual de CPU/RAM y tiempo promedio de ciclo.
    - Gráfico de líneas de doble eje para CPU vs Memoria.
    - Gráfico de dispersión para analizar la duración de ejecución de diferentes contextos (Ciclo Completo vs Análisis de Activo).
- `tests/dashboard/test_system_health.py`: Test de integración para verificar la correcta inserción y recuperación de métricas en la base de datos.

### 🧪 Testing
- Se creó y ejecutó `tests/dashboard/test_system_health.py`, verificando que `save_system_metrics` inserta datos correctamente y `get_system_metrics` los recupera con el formato adecuado (DataFrame con timestamps convertidos).
- Se verificó que el Dashboard carga correctamente la nueva página y maneja casos de datos vacíos sin errores.

### ⚠️ Notas
- Requiere ejecutar una migración de base de datos implícita (manejada por `CREATE TABLE IF NOT EXISTS` al iniciar).
- Dependencias añadidas: Ninguna nueva, utiliza `psutil` y `plotly` ya existentes.

### 🔗 Relacionado con
- Roadmap: Performance Monitoring (Scaling)
- Mejora propia: Observabilidad del Arquitecto
