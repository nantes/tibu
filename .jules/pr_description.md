## Whale Alert Integration (Sentido de Ballenas Granular)

### 🎯 Objetivo
Integrar la API de Whale Alert para detectar movimientos específicos de grandes entidades (ballenas) en tiempo real. Esto añade una capa de granularidad al análisis on-chain, permitiendo al bot reaccionar a flujos masivos de entrada/salida en exchanges que podrían preceder volatilidad, complementando los datos agregados de Santiment.

### 📝 Cambios Realizados
- `src/data/whale_alert_fetcher.py`: Nuevo módulo para interactuar con la API de Whale Alert. Implementa reintentos automáticos y mapeo de activos.
- `src/signals/whale_alert.py`: Lógica de análisis. Clasifica transacciones en Inflow (Bearish) y Outflow (Bullish) para generar una señal normalizada.
- `src/config/manager.py`: Actualizado para leer la configuración de Whale Alert.
- `config.json`: Añadida configuración y pesos para el nuevo sentido `whale_alert`.
- `src/main.py`: Integración del nuevo analizador en el ciclo de vida del bot (`TiburonBot`).
- `tests/`: Añadidos tests unitarios para fetcher y analyzer, y actualizado test de integración.

### 🧪 Testing
- Se crearon tests unitarios (`tests/data/test_whale_alert_fetcher.py`, `tests/signals/test_whale_alert.py`) verificando la lógica de interacción con la API y el cálculo de señales.
- Se ejecutó `tests/test_main.py` para verificar que la integración en el bucle principal no rompe la inicialización ni el ciclo de análisis.
- Se restauraron archivos dummy faltantes (`mexc_fetcher.py`, `macro_fetcher.py`) para permitir la ejecución exitosa de la suite de pruebas.

### ⚠️ Notas
- Requiere una API Key de Whale Alert configurada en el entorno (`WHALE_ALERT_API_KEY`). Si no está presente, el módulo se desactiva silenciosamente (retorna señal 0).
- Se asume que la respuesta de la API sigue el esquema estándar documentado.

### 🔗 Relacionado con
- Roadmap: Whale Alert Integration
