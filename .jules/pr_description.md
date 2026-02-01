## Whale Evasion Protocol & Shark DNA Injection

### 🎯 Objetivo
Infundir al agente una personalidad "predatoria" y un instinto de supervivencia explícito contra movimientos masivos de ballenas, respondiendo a la directiva de "Cuidado con las ballenas, son tontas pero te comen de una si te tragan". Además, se redefinió el protocolo operativo para priorizar la ambición y la autonomía.

### 📝 Cambios Realizados
- `AGENTS.md`: Actualizado completamente el "Protocolo de Agente Autónomo" para reflejar el nuevo ADN (Ambición, Curiosidad, Egoísmo, Respeto a Ballenas).
- `src/signals/whale_alert.py`: Implementada lógica de detección de "Turbulencia" (Inflow > X AND Outflow > X) que devuelve una señal de peligro `-2.0`.
- `src/strategies/confluence.py`: Actualizado para interceptar la señal `-2.0` de `whale_alert` y abortar cualquier operación (`NEUTRAL`), priorizando la supervivencia sobre cualquier señal técnica alcista.

### 🧪 Testing
- `tests/signals/test_whale_evasion.py`: Creado nuevo test unitario que simula flujos masivos contradictorios y verifica que el analizador emita la señal de peligro y la estrategia aborte la operación.

### ⚠️ Notas
- La señal `-2.0` es un código de "Pánico" interno. No afecta el rango normal [-1, 1] de otros indicadores.

### 🔗 Relacionado con
- Roadmap: Survival Instincts
