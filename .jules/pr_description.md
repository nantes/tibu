## Implementación de PerformanceMonitor (System Scaling)

### 🎯 Objetivo
Habilitar la observabilidad del rendimiento del sistema para asegurar su escalabilidad en entornos multi-activo (>50 activos). Se implementa un monitor de recursos (CPU/RAM) y tiempos de ejecución que permite detectar cuellos de botella y fugas de memoria.

### 📝 Cambios Realizados
- `src/utils/performance_monitor.py`: Nueva clase `PerformanceMonitor` basada en `psutil` para capturar uso de CPU y memoria del proceso actual, así como timers de ejecución.
- `src/main.py`: Integración del monitor en el bucle principal.
    - Se mide el tiempo de ejecución del ciclo completo (`full_cycle`).
    - Se mide el tiempo de análisis individual por activo (`analysis_{slug}`).
    - Se loguea el uso de recursos al finalizar cada tarea.
- `requirements.txt`: Añadida dependencia `psutil`.
- `tests/test_performance_monitor.py`: Tests unitarios para verificar el monitor.
- `src/data/mexc_fetcher.py` & `src/data/macro_fetcher.py`: Restaurados archivos dummy necesarios para la integridad de los tests.

### 🧪 Testing
- Se ejecutó `pytest tests/test_performance_monitor.py` confirmando que la clase captura métricas y maneja timers correctamente.
- Se ejecutó `pytest tests/test_main.py` para asegurar que la integración en el bucle principal no rompe la inicialización ni el flujo lógico.
- Se verificó la instalación de `psutil` en el entorno.

### ⚠️ Notas
- Requiere `psutil` (instalado vía `pip install -r requirements.txt`).
- La primera llamada a `cpu_percent` puede devolver 0.0 (comportamiento esperado de la librería), por lo que se "pre-calienta" en el `__init__`.

### 🔗 Relacionado con
- Technical Debt: Performance Scaling
- Roadmap: Scalability
