## Implement Advanced LLM Reasoning Chains (Agentic Mode)

### 🎯 Objetivo
Mejorar la capacidad de razonamiento y precisión de las señales del "Cerebro Profundo" (LLM) mediante la implementación de una cadena de pensamiento multi-agente. En lugar de una sola consulta, el sistema ahora puede simular un debate entre un Gestor de Riesgos (Paranoico), un Analista de Crecimiento (Agresivo) y un Gestor de Portafolio (Sintetizador).

### 📝 Cambios Realizados
- `src/signals/llm_analysis.py`:
  - Se implementó el método `execute_reasoning_chain` que orquesta la ejecución secuencial de 3 prompts especializados.
  - Se añadieron métodos para generar prompts específicos para cada "agente".
  - Se actualizó `get_llm_signal` para despachar al modo simple o agéntico según la configuración.
- `config.json`:
  - Se añadió la clave `"reasoning_mode": "simple"` (default) para permitir cambiar entre modos sin romper configuraciones existentes.
- `tests/test_agentic_reasoning.py`:
  - Se creó un nuevo archivo de pruebas para verificar el flujo de ejecución de múltiples pasos y el manejo de fallos (fallback).

### 🧪 Testing
- Se ejecutaron pruebas unitarias (`pytest tests/test_agentic_reasoning.py`) verificando:
  - La llamada secuencial a los 3 agentes (Riesgo, Oportunidad, Síntesis).
  - La correcta extracción y paso de información entre etapas.
  - El fallback a modo simple en caso de error en la cadena.
- Se verificó que las pruebas existentes (`tests/test_new_llm_providers.py`) siguen pasando.

### ⚠️ Notas
- El modo "agentic" triplica el número de llamadas al LLM por análisis. Se recomienda usar modelos rápidos/baratos (ej. Haiku, Flash, o Ollama local) o reservar para ciclos de alta confianza.
- Por defecto está desactivado (`simple` mode) para preservar estabilidad y costes.

### 🔗 Relacionado con
- Roadmap: Advanced LLM Reasoning Chains
