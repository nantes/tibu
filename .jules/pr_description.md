## Tiburon Oracle: Interfaz de Consulta en Lenguaje Natural

### 🎯 Objetivo
Implementar "Tiburon Oracle", un módulo que permite realizar consultas en lenguaje natural sobre el estado del sistema, operaciones recientes y datos de mercado, proporcionando respuestas precisas y basadas en datos ("precisión quirúrgica") utilizando el motor LLM existente.

### 📝 Cambios Realizados
- `src/oracle/tiburon_oracle.py`: Nueva clase `TiburonOracle` que:
    - Recupera contexto quirúrgico de `trade_log` (últimas 10 operaciones) y `market_data` (snapshot actual).
    - Calcula métricas de rendimiento en tiempo real.
    - Construye un prompt especializado para el LLM que fuerza respuestas basadas estrictamente en los datos proporcionados.
- `src/scripts/ask_oracle.py`: Script CLI para facilitar la interacción con el Oráculo (ej. `python -m src.scripts.ask_oracle "Cómo está el PnL?"`).
- `tests/oracle/test_tiburon_oracle.py`: Pruebas unitarias completas mockeando la base de datos y el LLM.
- `AGENTS.md`: Documentación actualizada.

### 🧪 Testing
- Se implementaron pruebas unitarias (`tests/oracle/test_tiburon_oracle.py`) que verifican:
    - Recuperación correcta de datos (trades, market, performance).
    - Construcción correcta del prompt para el LLM.
    - Manejo de respuestas del LLM.
- Ejecutado con `python -m pytest tests/oracle/test_tiburon_oracle.py` (Passed).

### ⚠️ Notas
- Reutiliza `src.signals.llm_analysis.LLMAnalyzer` para la comunicación con el LLM, aprovechando la configuración existente de proveedores (Ollama, OpenAI, etc.).
- Requiere que la base de datos `data/tiburon_lair.db` esté inicializada (maneja casos vacíos elegantemente).

### 🔗 Relacionado con
- Roadmap: Tiburon Oracle (Natural Language Query Interface)
