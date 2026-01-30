## Multi-Model LLM Support: Ollama & OpenAI

### 🎯 Objetivo
Habilitar la flexibilidad para usar diferentes proveedores de LLM en el "Cerebro Profundo". Anteriormente, el sistema estaba limitado a Ollama (modelos locales). Ahora soporta OpenAI (modelos en la nube) y está estructurado para añadir más proveedores fácilmente. Esto permite failover y acceso a razonamiento de mayor calidad (GPT-4o) cuando sea necesario.

### 📝 Cambios Realizados
- `src/signals/llm_analysis.py`: Refactorización completa implementando el patrón Strategy con la clase abstracta `LLMProvider` y las implementaciones `OllamaProvider` y `OpenAIProvider`.
- `config.json`: Actualización de la sección `llm` para incluir configuración de proveedores (`provider`, `openai`, `ollama`).
- `tests/signals/test_llm_analysis.py`: Reescrritura de tests para validar la lógica de selección de proveedores y el manejo correcto de respuestas de ambas APIs.

### 🧪 Testing
- **Unit Tests:** Ejecutado `python3 -m pytest tests/signals/test_llm_analysis.py` (6 tests passing).
- **Verificación de Integración:** Revisión manual de `src/main.py` para asegurar compatibilidad con la nueva inicialización de `LLMAnalyzer`.
- **Pre-commit:** Código verificado y aprobado.

### ⚠️ Notas
- Requiere definir `OPENAI_API_KEY` en `.env` si se configura `provider: "openai"`.
- Mantiene compatibilidad hacia atrás: si no se especifica `provider`, usa "ollama" por defecto.

### 🔗 Relacionado con
- Roadmap: Multi-Model LLM Support
