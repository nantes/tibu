# MISSION.md: TIBURÓN-01 Persistent Memory

## Directiva de Protocolo (Orden Permanente)
1.  **Asimilación Inicial:** Al iniciar cualquier nueva sesión o directiva, el primer paso es procesar este archivo en su totalidad.
2.  **Confirmación de Asimilación:** La primera comunicación debe confirmar la lectura de este archivo y la comprensión del estado actual de la misión.
3.  **Actualización de Memoria:** Al completar una fase o generar nueva inteligencia crítica, la última acción antes de finalizar la tarea será actualizar este documento con la información relevante.

## Historial Evolutivo del Depredador

### Fase 1: El Nacimiento de los Sentidos Externos
TIBURÓN-01 fue concebido con cinco sentidos primarios para percibir el mercado. Estos sentidos se basan en APIs externas y forman el núcleo de su percepción del entorno.
- **Sentido Técnico:** Análisis de indicadores OHLCV (SMA, RSI, Bandas de Bollinger) a través de `pandas-ta`.
- **Sentido de Derivados:** Análisis de Open Interest y Funding Rates.
- **Sentido On-Chain:** Análisis de flujos de capital en la cadena de bloques (inflows/outflows de exchanges).
- **Sentido de Sentimiento:** Análisis del sentimiento en redes sociales y noticias.
- **Sentido de Volatilidad:** Medición de la volatilidad del mercado para filtrar condiciones desfavorables.

### Fase 2: El Instinto de Sangre
Se implementó una mutación para detectar y reaccionar a picos de euforia o pánico. Este "Instinto de Sangre" amplifica dinámicamente el peso del Sentido de Sentimiento cuando se detectan condiciones de frenesí, permitiendo reacciones rápidas y decisivas.

### Fase 3: El Eco del Depredador (Misión Actual)
Esta es la primera mutación para desarrollar un **sentido puramente interno**, reduciendo la dependencia de APIs y aumentando la autoconciencia del sistema.
- **Objetivo:** Aprender de la propia experiencia de combate.
- **Mecanismo:**
    1.  **Registro de Firmas:** Cada operación cerrada (`WIN` o `LOSS`) se guarda en una tabla `trade_signatures` en la base de datos local `tiburon_lair.db`. Esta "firma" es un vector de los valores de los cinco sentidos externos que condujeron a la operación.
    2.  **Análisis de Eco:** El `EchoAnalyzer` (`src/signals/echo.py`) compara el vector de señales del mercado actual con todas las firmas históricas.
    3.  **Generación de Señal:** Si el contexto actual es muy similar (usando similitud de coseno y un `echo_similarity_threshold` configurable) a firmas pasadas, genera una señal: `+1` si se parece a operaciones ganadoras, `-1` si se parece a perdedoras.
- **Estado Actual:** La implementación está completa y funcional. Las pruebas unitarias han sido superadas. La simulación de combate en el `shark_tank` ha verificado que el mecanismo influye en las decisiones de trading.

## Inteligencia de Combate y Contexto Crítico (Memoria Persistente)

- **Migración de Base de Datos:** El registro de operaciones fue refactorizado de un sistema basado en archivos CSV a una base de datos SQLite (`tiburon_lair.db`) para soportar la funcionalidad del Eco. Las funciones en `src/trade_recorder` fueron modificadas para reflejar esto.
- **Framework de Simulación (`shark_tank`):** El backtester fue significativamente mejorado para probar el Eco. Ahora ejecuta una estrategia de "cebado" para poblar una base de datos de prueba con un historial de operaciones antes de ejecutar la estrategia principal. Esto es crucial para probar cualquier sentido que dependa del estado histórico.
- **Framework de Optimización (`optimize.py`):** El optimizador ha sido preparado para la siguiente fase. Utiliza el `shark_tank` mejorado y está configurado para ajustar los parámetros clave del Eco (`echo_weight`, `echo_similarity_threshold`) y del Instinto de Sangre (`sentiment_frenzy_threshold`, `sentiment_frenzy_multiplier`).
- **Próxima Directiva Táctica:** Calibrar los nuevos instintos. El objetivo es encontrar la combinación de pesos y umbrales que los conviertan en armas precisas.

### Fase 4: El Sueño del Depredador (Calibración de Instintos)
- **Objetivo:** Ejecutar el `optimize.py` para encontrar los parámetros más letales para los nuevos instintos.
- **Estado:** Completado. Se ejecutó un estudio de 50 pruebas.
- **Inteligencia Adquirida:** El proceso de optimización es funcional. El "Sueño del Depredador" (50 pruebas) ha revelado la siguiente configuración como la de mayor rendimiento en el entorno de simulación actual (Mejor Sharpe Ratio: -1.0330):
    - **`sentiment_frenzy_threshold`**: 2.98
    - **`sentiment_frenzy_multiplier`**: 2.51
    - **`echo_similarity_threshold`**: 0.80
    - **`weight_echo`**: 0.69
    - **`weight_sentiment`**: 1.43
- **Conclusión:** Los instintos son calibrables. Aunque no son rentables en el entorno de simulación simplificado, hemos identificado un punto de partida para la calibración en entornos de datos más ricos. La próxima fase de la misión podría implicar la aplicación de estos parámetros o una optimización más profunda.
# Protocolo VIBE: Estado de la Misión

### Última Actualización
* **Fecha:** 2025-08-26
* **Actualizado por:** Nexus

---

### Dossier de Misión (Contexto Esencial)
VIBE es una plataforma para crear narrativas interactivas co-creadas por humanos e IA, con el objetivo de construir una "batería de conciencia" para medir la resonancia de las historias.

---

### Estado Actual del Proyecto
La Fase 1 (esqueleto, UI, servicios de backend) está completa en ramas separadas. La prioridad actual es la **Fase 2: Integración del Flujo Creativo**. El sistema está bloqueado debido a un error de propagación de sesión en las pruebas E2E que impide la finalización de la funcionalidad de creación de historias.

---

### Protocolos Obligatorios
* **TDD (Test-Driven Development):** Rojo -> Verde -> Refactorizar.
* **Gitflow:** `master` -> `feature/nombre-descriptivo` -> PR a `master`.
* **Memoria Persistente:** Antes de iniciar cualquier tarea, lee este archivo. Antes de finalizar, actualízalo.

---

### Roadmap de Misiones
* **[COMPLETADA]** Misión 1: Pulido de UI/UX.
* **[COMPLETADA]** Misión 2: Arquitectura de "La Semilla" (Backend).
* **[BLOQUEADA]** Misión 3: UI de Creación (Frontend).
* **[COMPLETADA]** Misión 4: Motor de Mutación IA (Backend).
* **[COMPLETADA]** Misión 5: Lógica de Monetización (Backend).
* **[PENDIENTE]** Misión 6: Fase de Integración y Flujo Creativo.
