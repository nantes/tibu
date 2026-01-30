## Legacy Test Cleanup: TiburonBot & Circuit Breaker Robustness

### 🎯 Objetivo
Resolver la deuda técnica relacionada con tests obsoletos o insuficientes, específicamente `tests/test_main.py` y `tests/test_circuit_breaker.py`. El objetivo es asegurar que el núcleo del sistema (`TiburonBot`) tenga una cobertura de pruebas sólida tras los cambios arquitectónicos recientes (Meta-Agent, Multi-Asset, etc.) y corregir tests inestables.

### 📝 Cambios Realizados
- `tests/test_main.py`: Reescrito completamente. Ahora incluye pruebas para:
    - Inicialización de componentes (MetaAgent, Broker, Analyzers).
    - Ejecución de ciclos ligeros (Light Cycle).
    - Ciclo de análisis completo (`_run_analysis_cycle`), verificando la cadena desde fetchers -> señales -> decisión -> ejecución de orden (Broker).
    - Protocolo de Salud Sensorial.
    - Manejo de comandos de Telegram (`/status`, `/force`, `/stop`).
- `tests/test_circuit_breaker.py`: Corregido el problema de timeout. Se utiliza `mock` en `wake_event.wait` en lugar de solo en `time.sleep` para evitar esperas reales durante las pruebas.
- `src/main.py`: Se corrigió un bug (`OverflowError`) en el hilo de heartbeat que ocurría cuando el ciclo ligero estaba desactivado (tiempo infinito), mejorando la robustez del logging.

### 🧪 Testing
- **Unit Tests:**
    - `python -m pytest tests/test_main.py`: PASSED (5 tests). Verificada la cobertura de escenarios de compra, inicialización y fallo de sensores.
    - `python -m pytest tests/test_circuit_breaker.py`: PASSED (3 tests). Verificado que el Circuit Breaker dispara correctamente sin timeouts.
- **Validación Manual:** Se verificó que el error de `OverflowError` desaparece con el parche aplicado.

### ⚠️ Notas
- Ninguna. Cambios puramente en tests y manejo de errores de logging.

### 🔗 Relacionado con
- Technical Debt: Legacy Test Cleanup
