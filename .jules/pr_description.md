## Multi-Model Agent Debate (Singularity Protocol Enhancement)

### 🎯 Objetivo
Habilitar la capacidad de "Multi-Model Agent Debate" en el `LLMAnalyzer` (Cerebro Profundo). Esto permite asignar diferentes proveedores de IA (ej. Claude 3 Opus para Riesgo, GPT-4o para Crecimiento, Llama 3 para Síntesis) a cada paso de la cadena de razonamiento agéntico, maximizando las fortalezas específicas de cada modelo y reduciendo el sesgo de un solo proveedor.

### 📝 Cambios Realizados
- `src/signals/llm_analysis.py`:
    - Refactorizada la clase `LLMAnalyzer` para soportar múltiples instancias de proveedores.
    - Añadido método `_get_provider_for_role(role)` que busca la configuración específica en `agent_roles`.
    - Actualizado `execute_reasoning_chain` para invocar dinámicamente al proveedor correcto para `risk_analyst`, `growth_analyst` y `portfolio_manager`.
    - Mejorado `_initialize_provider` para manejar correctamente los modelos por defecto específicos de cada proveedor (restaurando comportamiento previo para Anthropic/OpenAI/Gemini).
    - Eliminado comentarios internos no profesionales.
- `config.json`: Añadida sección `agent_roles` dentro del bloque `llm` como plantilla.
- `tests/test_agentic_reasoning.py`: Añadido test `test_multi_model_debate` que verifica con mocks que cada paso de la cadena utiliza el proveedor configurado correcto.

### 🧪 Testing
- Ejecutado `python3 -m pytest tests/test_agentic_reasoning.py` exitosamente (4 tests pasados).
- Verificado que el sistema utiliza defaults sensatos si no se especifica una configuración de roles.

### ⚠️ Notas
- Si se utiliza `agent_roles` en `config.json`, asegúrese de tener las API KEYS correspondientes en el `.env`.
- El sistema hace fallback a `ollama` (o el proveedor principal) si un rol no tiene configuración específica.

### 🔗 Relacionado con
- Roadmap: Multi-Model Agent Debate
