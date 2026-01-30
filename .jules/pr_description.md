## Refactor: Migrate from google-generativeai to google-genai SDK

### 🎯 Objetivo
Migrar la integración de Google Gemini de la librería obsoleta `google-generativeai` al nuevo SDK oficial `google-genai`. Esto resuelve la deuda técnica identificada y elimina advertencias de deprecación futuras.

### 📝 Cambios Realizados
- `requirements.txt`: Reemplazo de dependencia `google-generativeai` -> `google-genai`.
- `src/signals/llm_analysis.py`:
    - Actualización de imports (`from google import genai`).
    - Inicialización de cliente usando `genai.Client`.
    - Uso de `types.GenerateContentConfig` para solicitar respuestas en JSON.
- `tests/test_new_llm_providers.py`:
    - Actualización de fixtures y mocks para simular `genai.Client` y `models.generate_content`.

### 🧪 Testing
- Se ejecutaron los tests unitarios en `tests/test_new_llm_providers.py`.
- Resultado: 5 tests pasaron exitosamente (incluyendo verificación de flujo normal y fallback).

### ⚠️ Notas
- Este es un cambio de dependencia interna. La interfaz de `LLMAnalyzer` no cambia.
- Requiere reinstalar dependencias (`pip install -r requirements.txt`).

### 🔗 Relacionado con
- Technical Debt: Google GenAI Deprecation (Resuelto)
- Roadmap: N/A
