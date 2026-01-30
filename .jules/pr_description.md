## Cleanup: Remove Deprecated Scripts and Artifacts

### 🎯 Objetivo
Eliminar deuda técnica mediante la remoción de scripts obsoletos (`optimize.py`, `run_backtest.py`) que residían en el directorio raíz y causaban confusión con los módulos reales en `shark_tank/` y `src/learning/`. Además, mejorar la higiene del repositorio actualizando `.gitignore`.

### 📝 Cambios Realizados
- `optimize.py`: Eliminado (era un script roto que intentaba importar módulos inexistentes).
- `run_backtest.py`: Eliminado (versión obsoleta y hardcoded del motor de backtest).
- `shark_tank/data/bitcoin_2y.csv`: Eliminado (solo usado por el script obsoleto).
- `.gitignore`: Añadidos archivos temporales de scripts de automatización (`.branches_before`, `prompt_context.txt`, etc.).

### 🧪 Testing
- **Verificación de Limpieza:** Se confirmó que los archivos fueron eliminados.
- **Integridad del Sistema:** Se ejecutó `python3 -m shark_tank.run_backtest` para asegurar que el motor de backtest legítimo funciona correctamente y no dependía de los archivos eliminados. La simulación se inició y generó señales correctamente.

### ⚠️ Notas
- Ninguna. Cambio seguro de limpieza.

### 🔗 Relacionado con
- Technical Debt: Cleanup of Deprecated Scripts
