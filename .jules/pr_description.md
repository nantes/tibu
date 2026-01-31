## Dashboard Oracle Integration & Enhanced Context

### 🎯 Objetivo
Integrar el "Tiburon Oracle" en el Dashboard de Streamlit para proporcionar una interfaz de chat interactiva que permita a los usuarios interrogar al sistema sobre su estado, operaciones y razonamiento interno. Además, expandir el contexto del Oráculo para incluir los logs de análisis LLM recientes, permitiendo preguntas sobre "por qué" se tomó una decisión específica.

### 📝 Cambios Realizados
- `src/dashboard/app.py`: Añadida página "Oracle" con interfaz de chat (Session State).
- `src/oracle/tiburon_oracle.py`:
    - Implementado `_get_recent_llm_logs` para recuperar trazas de razonamiento.
    - Actualizado `ask` para inyectar estos logs en el contexto del sistema.
- `tests/oracle/test_tiburon_oracle.py`: Actualizados tests unitarios para cubrir la nueva funcionalidad.
- `AGENTS.md`: Documentada la mejora en "Recent Fixes".

### 🧪 Testing
- **Unit Tests:** `python -m pytest tests/oracle/test_tiburon_oracle.py` (Passed).
- **Manual Verification:** Revisión de código para asegurar integración correcta de Streamlit UI y lógica de backend.

### ⚠️ Notas
- Requiere que la tabla `llm_analysis_logs` exista (ya implementada en iteraciones anteriores).
- El dashboard mantiene el historial de chat solo durante la sesión actual del navegador.

### 🔗 Relacionado con
- Roadmap: Integrar el Oráculo en el Dashboard de Streamlit.
- Roadmap: Permitir consultas sobre logs de análisis LLM pasados.
