## Legacy Data Fetcher Refactoring

### 🎯 Objetivo
Resolver la deuda técnica relacionada con la estructura de archivos y pruebas de los fetchers de datos. `src/data_fetcher.py` tenía un nombre ambiguo y su test `tests/test_data_fetcher.py` estaba desubicado, lo que dificultaba el mantenimiento y comprensión del código, especialmente tras la migración parcial a una estructura modular en `src/data/`.

### 📝 Cambios Realizados
- `src/data_fetcher.py`: Renombrado a `src/data/santiment_fetcher.py` para reflejar explícitamente su responsabilidad (obtención de datos de Santiment).
- `tests/test_data_fetcher.py`: Movido a `tests/data/test_santiment_fetcher.py` y refactorizado para apuntar al nuevo módulo.
- `src/main.py`: Actualizadas las importaciones para usar la nueva ruta `src.data.santiment_fetcher`.

### 🧪 Testing
- Se ejecutó `python -m unittest tests/data/test_santiment_fetcher.py` confirmando que todos los casos de prueba (éxito, fallo, batch fetch) pasan correctamente en la nueva ubicación.
- Se ejecutó `python -m unittest tests/test_main.py` para verificar que la integración con el bucle principal (`TiburonBot`) sigue funcionando sin regresiones.

### ⚠️ Notas
- Este cambio es puramente de refactorización y estructura; no altera la lógica de negocio de obtención de datos.

### 🔗 Relacionado con
- Technical Debt: Legacy Data Fetcher Tests
