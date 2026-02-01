## feat(learning): implement persistent fitness cache

### 🎯 Objetivo
Habilitar la persistencia de los resultados de optimización (fitness cache) entre ejecuciones del bot. Esto permite que el sistema "aprenda" y recuerde qué combinaciones de parámetros funcionan mal o bien para un conjunto de datos específico, evitando re-calcular simulaciones costosas si el bot se reinicia o si se ejecuta la optimización nuevamente sobre los mismos datos.

### 📝 Cambios Realizados
- `src/learning/parameter_optimizer.py`:
  - Implementado `_get_data_signature()` que genera un hash MD5 único basado en el régimen actual, la longitud del DataFrame y sus fechas de inicio/fin.
  - Implementado `_load_persistent_cache()` y `_save_persistent_cache()` utilizando `pickle` para guardar el diccionario de fitness en `data/cache/`.
  - Actualizado `optimize()` para cargar la caché al inicio y guardarla al final.
- `tests/learning/test_optimizer_persistence.py`: Creado nuevo archivo de tests para verificar:
  - Creación de archivos de caché.
  - Carga correcta y evitación de re-cálculo (hit rate).
  - Invalidación de caché ante cambios en régimen o datos (longitud/fechas).

### 🧪 Testing
- Se ejecutó `python -m pytest tests/learning/test_optimizer_persistence.py` y se verificó que todos los tests pasan.
- Se verificó que los archivos `.pkl` se crean en `data/cache/` con nombres hasheados únicos.

### ⚠️ Notas
- Los archivos de caché pueden crecer en número si los datos cambian frecuentemente (ej. cada día nuevo genera un hash diferente). Se sugiere limpieza periódica en el futuro.

### 🔗 Relacionado con
- Roadmap: Self-Learning Persistence
