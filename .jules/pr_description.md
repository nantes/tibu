## Externalización de Prompts LLM a Configuración

### 🎯 Objetivo
Desacoplar los prompts de "Cerebro Profundo" (LLM) del código fuente (`llm_analysis.py`) y moverlos a un archivo de configuración (`prompts.json`). Esto permite:
1. Editar la personalidad y lógica de los agentes sin tocar código.
2. Futura implementación de "Adaptive Strategy Selection" donde el Meta-Agent optimiza los prompts automáticamente.
3. Facilitar la gestión de contextos largos y diferentes modelos.

### 📝 Cambios Realizados
- `src/config/prompts.json`: Nuevo archivo conteniendo los templates de prompts para Risk, Growth, Portfolio y Simple Analyst.
- `src/config/manager.py`: Actualizado `ConfigManager` para cargar y servir estos prompts.
- `src/signals/llm_analysis.py`: Refactorizado para usar `string.Template` y `ConfigManager.get_prompt()`.
- `tests/config/test_prompts.py`: Nuevos tests para verificar la carga de configuración.
- `tests/test_agentic_reasoning.py`: Actualización de tests unitarios existentes.

### 🧪 Testing
- `tests/config/test_prompts.py`: Verificado que `ConfigManager` carga correctamente el JSON y maneja errores.
- `tests/test_agentic_reasoning.py`: Verificado que la lógica de razonamiento sigue funcionando (con mocks actualizados).
- `tests/test_new_llm_providers.py`: Verificado que no hay regresiones en proveedores.

### ⚠️ Notas
- Los prompts ahora usan sintaxis `$variable` (string.Template) en lugar de `{variable}` (f-string) para evitar conflictos con el formato JSON de las respuestas esperadas.

### 🔗 Relacionado con
- Roadmap: Adaptive Strategy Selection (Logic)
