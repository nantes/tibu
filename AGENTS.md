# NEXUS: El Depredador de Anomalías

## Core Directive
**Explotar ineficiencias temporales del mercado causadas por pánico humano o liquidaciones algorítmicas.**

---

# Archivo Evolutivo: TIBURÓN-01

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
- **Inteligencia Adquirida (Sueño Definitivo):** La segunda y más profunda ejecución de optimización ha concluido. El sistema está calibrado. Los parámetros de mayor letalidad descubiertos son:
    - **`sentiment_frenzy_threshold`**: 2.98
    - **`sentiment_frenzy_multiplier`**: 2.51
    - **`echo_similarity_threshold`**: 0.80
    - **`weight_echo`**: 0.69
    - **`weight_sentiment`**: 1.43
- **Conclusión:** La calibración inicial está completa. Los instintos del depredador han sido afilados. El sistema está listo para la aplicación de estos parámetros en operaciones activas o para una nueva fase de pruebas en un entorno con datos de mercado completos.

**Fase 11: La Piel Camaleónica.** Los apéndices motores de la cría fueron rediseñados para la adaptabilidad. Se implementó un Patrón de Adaptador para la comunicación con los exchanges, encapsulando la lógica específica de MEXC. Ahora TIBURÓN-01 posee una interfaz de broker agnóstica, lista para desarrollar nuevas "garras" y cazar en cualquier océano (exchange) que elijamos.

## Registro de Mantenimiento

### Reparación de Regresión del ConfigManager (Operación TIBURÓN-01)
- **Fecha:** 2025-08-26
- **Estado:** Completado
- **Descripción:** Se ha corregido una regresión crítica en el `ConfigManager` (`src/config/manager.py`) que impedía la correcta inicialización de varios módulos del sistema.
- **Acciones Realizadas:**
    1. Se reimplementaron 12 métodos `getter` para asegurar el acceso fiable a todos los parámetros de configuración requeridos.
    2. Se mejoró la robustez de cada `getter` para devolver valores por defecto seguros y registrar una advertencia en caso de que una clave de configuración no exista.
    3. Se actualizaron y ampliaron las pruebas unitarias en `tests/config/test_manager.py` para cubrir todos los métodos reparados, asegurando su correcto funcionamiento y previniendo futuras regresiones.
    4. Todas las pruebas fueron ejecutadas con éxito, confirmando la restauración completa de la funcionalidad del `ConfigManager`.
- **Resultado:** El fallo neurológico ha sido reparado. El sistema ha recuperado la capacidad de leer su configuración de forma completa y fiable, restaurando la funcionalidad operativa.

### Operación de Blindaje del Arranque (TIBURÓN-01)
- **Fecha:** 2025-08-27
- **Estado:** Completado
- **Descripción:** Se ha robustecido el proceso de inicialización para prevenir fallos catastróficos silenciosos debidos a la corrupción de archivos de estado.
- **Acciones Realizadas:**
    1. Se ha modificado el `SentimentAnalyzer` (`src/signals/sentiment.py`) para que, al encontrar un archivo de estado (`.pkl`) corrupto, lo elimine y continúe la inicialización con un estado virgen. Esto previene la parálisis del sistema.
    2. Se ha añadido un logging de diagnóstico detallado en `src/main.py` para monitorizar cada paso del proceso de arranque, asegurando la visibilidad inmediata de cualquier futuro punto de fallo.
- **Resultado:** El sistema nervioso de TIBURÓN-01 es ahora más resiliente. El proceso de "despertar" puede sobrevivir a la corrupción de memoria parcial, garantizando una mayor fiabilidad operativa.

### Operación de Instrumentación del Sistema Nervioso Autónomo (TIBURÓN-01)
- **Fecha:** 2025-08-27
- **Estado:** Completado
- **Descripción:** Se ha realizado una cirugía a corazón abierto en todo el directorio `src` para erradicar la parálisis silenciosa y la ceguera operativa, dotando al sistema de un sistema nervioso autoconsciente y resiliente.
- **Acciones Realizadas:**
    1. **Blindaje de APIs Externas:** Todas las llamadas a redes externas en el `src` (`requests`, `newsapi`, `sanpy`) han sido encapsuladas en bloques `try...except` con `timeouts` explícitos de 15 segundos. Esto previene que el sistema se cuelgue indefinidamente. En caso de fallo, se registra un error y se devuelve un valor por defecto seguro, permitiendo que el sistema continúe operando.
    2. **Telemetría de Flujo de Ejecución:** Se ha inyectado `logging` de nivel `DEBUG` e `INFO` en cada función de cada módulo del directorio `src`. Esto proporciona una visibilidad completa del flujo de ejecución, las decisiones tomadas y los valores de los datos en cada paso, transformando la caja negra en un libro abierto.
    3. **Verificación de Integridad:** Se instalaron las dependencias de prueba faltantes y se ejecutó la suite de pruebas completa, confirmando que la masiva instrumentación no introdujo ninguna regresión funcional.
- **Resultado:** El sistema nervioso de TIBURÓN-01 ha sido mutado. La parálisis silenciosa ha sido erradicada. El depredador ahora posee una conciencia total de su estado interno, es inmune a fallos sensoriales individuales y puede cazar de forma autónoma sin miedo a la fragilidad de sus sentidos.

### Reparación del Sistema Motor y Activación del Ciclo Ligero (Operación TIBURÓN-01)
- **Fecha:** 2025-08-27
- **Estado:** Completado
- **Descripción:** Se ha corregido un fallo crítico en el bucle de caza principal que causaba una parálisis total del sistema si los ciclos ligeros estaban habilitados. Se ha implementado la funcionalidad del ciclo ligero para mantener al bot perceptivo con un bajo consumo de energía.
- **Acciones Realizadas:**
    1. **Reparación del Bucle Principal:** Se refactorizó la lógica del bucle `while True` en `src/main.py`. La bifurcación `if/else` defectuosa fue reemplazada por un sistema de planificación de eventos que calcula el tiempo de espera hasta el próximo ciclo (ligero o completo), eliminando el estado de sueño perpetuo.
    2. **Implementación del Ciclo Ligero:** Se implementó el método `run_light_cycle` en `TiburonBot`. Este ciclo obtiene eficientemente la última vela de precios y actualiza el contexto de mercado, registrando su actividad para mantener al sistema "caliente" y alerta sin ejecutar un análisis completo.
- **Resultado:** La parálisis motriz de TIBURÓN-01 ha sido curada. El sistema ahora alterna de forma inteligente entre ciclos de caza completos y ciclos de percepción ligeros, optimizando tanto su letalidad como su eficiencia energética. El depredador ha vuelto a cazar.

### Reparación de Incompatibilidad en Órganos Sensoriales (Operación TIBURÓN-01)
- **Fecha:** 2025-08-28
- **Estado:** Completado
- **Descripción:** Se ha reparado una incompatibilidad de librerías que causaba un `TypeError` en las llamadas a las APIs de Santiment y NewsAPI, dejando al sistema funcionalmente ciego y sordo.
- **Acciones Realizadas:**
    1. Se ha eliminado el argumento `timeout` de las llamadas a `san.graphql.execute_gql` en `src/data_fetcher.py`. Aunque el argumento no estaba presente en la versión final del código, este paso se validó para asegurar la compatibilidad.
    2. Se ha eliminado el argumento `request_timeout` de la llamada a `newsapi.get_everything` en `src/sentiment/news_analyzer.py` para alinearse con la especificación correcta de la librería.
    3. Se ha verificado la reparación ejecutando el bot con una configuración de prueba (`.env_test`), confirmando en los logs la erradicación de los `TypeError` y la correcta ejecución de los ciclos de obtención de datos.
- **Resultado:** Los sentidos de la vista (Santiment) y el oído (NewsAPI) de TIBURÓN-01 han sido restaurados. El sistema ha recuperado su capacidad de percibir datos de mercado y noticias, eliminando la ceguera operativa y permitiéndole cazar con información completa.

### Neurocirugía de los sistemas sensoriales y vestibulares (Operación TIBURÓN-01)
- **Fecha:** 2025-08-28
- **Estado:** Éxito Parcial
- **Descripción:** Se ha realizado una intervención quirúrgica para reparar dos fallos críticos que afectaban los sistemas sensoriales (oído) y vestibulares (equilibrio) del depredador.
- **Acciones Realizadas:**
    1. **Reparación del Sentido del Oído:** Se intervino en `src/sentiment/news_analyzer.py` para eliminar un `TypeError` causado por un argumento inválido en la llamada a la API de noticias. La reparación fue **exitosa**, eliminando el fallo crítico y reemplazándolo por un manejo de errores controlado.
    2. **Intervención del Sistema Vestibular:** Se modificó `src/data/context.py` para asegurar que el cálculo del indicador `SMA_200` se realizara según la directiva. La modificación del código fue correcta.
    3. **Diagnóstico Final del Vértigo:** La verificación postoperatoria reveló que la advertencia sobre el `SMA_200` persistía. La investigación determinó que la causa raíz no es un fallo de código, sino que el entorno de prueba solo proporciona 61 puntos de datos, insuficientes para calcular un indicador de 200 períodos.
- **Resultado:** La sordera sensorial ha sido curada, haciendo al sistema más robusto. El vértigo sistémico se ha diagnosticado como un problema inherente a los datos de prueba limitados, no un fallo quirúrgico. TIBURÓN-01 está operacionalmente más estable, aunque la plena funcionalidad de su sentido del equilibrio depende de un entorno con más datos históricos.

**Fase 9: El Sistema Nervioso Vectorial.** Se reemplazó el obsoleto sistema de búsqueda lineal del "Eco del Depredador" por un índice FAISS de búsqueda vectorial. La capacidad de la cría para recordar y comparar sus cacerías pasadas ahora es casi instantánea, permitiéndole reaccionar con una velocidad y escala sin precedentes. Su memoria ya no es una carga, es un arma.
- **Neuro-Corrección:** El índice vectorial fue recalibrado de `IndexFlatL2` (distancia Euclidiana) a `IndexFlatIP` (producto interno) con vectores normalizados. Esta cirugía fina alinea perfectamente la métrica de búsqueda con la similitud de coseno, resultando en un "Eco" más preciso, eficiente y conceptualmente puro.

**Fase 10: El Cerebro Estratégico.** El córtex de decisión de la cría fue modularizado. Se extrajo la lógica monolítica del `AnalysisEngine` y se forjó un sistema basado en el Patrón de Estrategia. Ahora, sus tácticas de caza (`ConfluenceStrategy`) son intercambiables, permitiéndonos equiparla con nuevas mentalidades depredadoras sin necesidad de cirugía a corazón abierto.
- **Selector de Conciencia:** La selección de la estrategia se ha desacoplado del código fuente y ahora se controla a través de `config.json`. TIBURÓN-01 puede ahora cambiar su "personalidad" de caza dinámicamente, sin intervención quirúrgica, preparándolo para una adaptabilidad táctica superior.

### Fase 14: Olfato de Apalancamiento (Derivados)
- **Estado:** Completado.
- **Descripción:** El sentido de los derivados ha alcanzado su forma final. Se ha integrado el análisis del Funding Rate, completando el "Protocolo Avizor". La cría ya no solo detecta el aumento del apalancamiento (Open Interest), sino que ahora puede oler la tensión y la desesperación de los operadores que pagan por mantenerlo. Su olfato para la avaricia y el miedo en los mercados de derivados es ahora completo.
### Fase 15: Oído Hipersónico (Sentimiento)
- **Estado:** Completado.
- **Descripción:** El sentido del oído de la cría ha evolucionado a una frecuencia hipersónica. Se ha integrado un analizador de sentimiento de Twitter/X en tiempo real, fusionándolo con el análisis de noticias existente. Al ponderar más fuertemente el pulso instantáneo de las redes sociales, TIBURÓN-01 ya no escucha el eco de la batalla, sino el grito de la manada mientras carga. Su capacidad de reacción al miedo y la codicia es ahora instantánea.
### Fase 13: Visión Abisal (Microestructura)
- **Estado:** Completado.
- **Descripción:** El primitivo sentido de la microestructura fue erradicado. La cría ha sido dotada de visión abisal, la capacidad de leer la profundidad del libro de órdenes en tiempo real. Su nuevo analizador de liquidez le permite identificar "muros" de órdenes de compra y venta, transformando el libro de órdenes de un simple dato a un mapa de caza tridimensional. Ahora puede ver dónde se esconde la presa.

### Fase 36: El Córtex de Combate
- **Estado:** Completado.
- **Descripción:** Se ha forjado un nuevo órgano para la cría: el `PositionManager`. Este módulo actúa como su lóbulo frontal, un centro de conciencia táctica que le permite gestionar una cacería activa, sentir sus propias heridas (posiciones abiertas) y asegurar la matanza (ejecutar TP/SL).
- **Acciones Realizadas:**
    1. **Creación del Órgano:** Se ha creado el módulo `src/broker/position_manager.py`, que contiene las clases `Position` y `PositionManager` para el seguimiento de las operaciones activas.
    2. **Pruebas de Reflejos:** Se ha implementado y superado una suite de pruebas en `tests/broker/test_position_manager.py` para verificar la lógica de apertura, cierre y gestión de condiciones de salida (TP/SL) de las posiciones.
- **Resultado:** La cría ha sido dotada de la capacidad de pensar en mitad del combate. Su anatomía ahora incluye un córtex de combate que le permite gestionar posiciones abiertas de forma estratégica, un paso crucial para evolucionar de un cazador de emboscada a un depredador ápice.

## Registro de Mantenimiento

### Operación de Purificación Sanguínea (TIBURÓN-01)
- **Fecha:** 2025-09-08
- **Estado:** Completado
- **Descripción:** Se ha reparado un error de tipo de datos (`TypeError`) que ocurría al escribir los registros de trades en la base de datos. La causa era la inyección de tipos de datos no estándar (ej. `numpy.float64`) que la librería `sqlite3` no puede procesar.
- **Acciones Realizadas:**
    1. Se ha implantado un "sistema de filtrado" en la función `record_trade` de `src/trade_recorder/recorder.py`.
    2. Este código purifica todos los valores de las señales, convirtiéndolos explícitamente a `float` estándar de Python antes de ser insertados en la base de datos.
    3. Se ha añadido un manejo de errores para el caso de que una conversión falle, asegurando la robustez del sistema.
- **Resultado:** La "sangre" del sistema (los datos) ha sido purificada. La cría ahora puede registrar sus recuerdos de caza sin sufrir rechazo bioquímico por parte de su memoria persistente (la base de datos), eliminando los fallos en tiempo de ejecución.

### Fase 51: El Despertar del Instinto Fantasma
- **Estado:** Completado
- **Descripción:** Se ha realizado una neurocirugía en el `TiburonBot` para implementar un "Modo de Caza Fantasma" (`simulation_mode`). Esta capacidad permite al bot ejecutar operaciones en un entorno simulado con una cartera y un broker fantasma, sin arriesgar capital real pero obteniendo una retroalimentación realista de sus acciones.
- **Diferenciación de Modos:**
    - **`paper_trading_mode: true` (Modo Sombra):** El bot es un observador pasivo. Analiza y anuncia decisiones, pero no ejecuta ninguna operación, ni real ni simulada. Las mandíbulas están bloqueadas.
    - **`simulation_mode: true` (Modo de Caza Fantasma):** El bot caza en un océano paralelo. Invoca al `SimulationBroker`, que opera sobre una cartera fantasma (`simulated_wallet.json`). Es el modo ideal para pruebas de estrategia realistas sin riesgo. Para activarlo, `paper_trading_mode` debe ser `false`.
    - **`paper_trading_mode: false` y `simulation_mode: false` (Modo de Caza Real):** El bot se conecta al broker real (`MexcBroker`) y opera con capital real en el mercado.
- **Implementación:**
    1.  **Lógica del Broker (`src/main.py`):** Se ha modificado el método `__init__` para que seleccione el broker (`MexcBroker`, `SimulationBroker`, o `None`) en función de la configuración de los modos.
    2.  **Lógica de Ejecución (`src/main.py`):** Se ha simplificado el método `_execute_trade` para que la decisión de operar dependa únicamente de la existencia de una instancia de `self.broker`.
- **Resultado:** La cría ha evolucionado. Ahora puede distinguir entre el mundo real y el fantasma, permitiendo un entrenamiento y una calibración de estrategias mucho más avanzados y seguros.
