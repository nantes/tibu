# Memory Log - TIBURÓN-01

## 2025-05-24
**Tarea:** Integrate Whale Transaction Counts (Whale Sense)
**Por qué:** Para mejorar la precisión del "On-chain Sense" y cumplir con el roadmap de "Alternative Data". Las ballenas a menudo preceden grandes movimientos de precios.
**Qué hice:**
- Modifiqué `src/database/manager.py` para añadir columnas `whale_tx_100k` y `whale_tx_1m` con migración automática.
- Actualicé `src/data_fetcher.py` para incluir estas métricas en la consulta GraphQL unificada.
- Actualicé `src/onchain/analyzer.py` para calcular estadísticas (Z-scores) de la actividad de ballenas.
- Implementé la lógica de "Amplificador" en `src/signals/onchain.py`: si hay "Whale Frenzy" (Z > 2.0), el umbral de señal se vuelve más sensible (0.8 vs 1.5).
- Actualicé los tests unitarios para verificar la nueva lógica.
**Problemas encontrados:**
- Error inicial con `pytest` por falta de `PYTHONPATH`. Solucionado exportando la variable.
- Fallo en test de Z-score debido a desviación estándar cero en datos mockeados planos. Solucionado añadiendo varianza al mock.
**Pendiente:**
- Considerar integrar "Whale Alert API" externa si Santiment no es suficiente, aunque por ahora los datos de Santiment cubren la necesidad.
