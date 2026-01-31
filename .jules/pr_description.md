## Annotated Tooltips for Event Markers

### 🎯 Objetivo
Mejorar la observabilidad del Dashboard permitiendo a los usuarios ver qué cambió exactamente (parámetros y magnitudes) durante cada evento de optimización directamente en el gráfico de correlación.

### 📝 Cambios Realizados
- `src/dashboard/charts.py`: Se implementó la lógica de generación de tooltips anotados. Calcula la diferencia (`diff`) entre los parámetros de optimizaciones consecutivas y formatea un resumen HTML.
- `src/dashboard/app.py`: Se actualizó para identificar y pasar dinámicamente las columnas de parámetros relevantes al generador de gráficos.
- `tests/dashboard/test_charts.py`: Se añadieron tests unitarios para verificar la correcta generación del texto de los tooltips y el manejo de múltiples parámetros.

### 🧪 Testing
- Se ejecutó `python3 -m pytest tests/dashboard/test_charts.py` verificando que los tooltips contienen el texto esperado (ej. `rsi_len: 14 -> 16 (+2)`).

### ⚠️ Notas
- Requiere que `pandas` esté correctamente instalado en el entorno (manejado vía `requirements.txt`).

### 🔗 Relacionado con
- Technical Debt: N/A
- Roadmap: 74. Annotated Tooltips for Event Markers
