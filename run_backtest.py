import pandas as pd
import logging
from datetime import datetime

# Importar los órganos vitales de TIBURÓN
from src.config.manager import ConfigManager
from src.data.context import MarketDataContext
from src.analysis import AnalysisEngine
from src.strategies import STRATEGY_MAP
from src.broker.simulation_broker import SimulationBroker
from src.trade_recorder.recorder import record_trade
from src.config.logger import setup_logger
from src.signals.echo import EchoAnalyzer
from src.correlation.analyzer import EcosystemAnalyzer

# Configuración inicial del sistema nervioso
setup_logger()
logger = logging.getLogger(__name__)

def run_backtest():
    """
    El corazón de la simulación. Orquesta la cacería a través del tiempo.
    """
    logger.info("--- INICIANDO PROTOCOLO DE CAZA SIMULADA (BACKTEST) ---")

    # 1. Cargar el ADN y los órganos
    config_manager = ConfigManager()
    sim_broker = SimulationBroker()
    strategy_config = config_manager.get_strategy_config()
    strategy_name = strategy_config.get("name")
    strategy_class = STRATEGY_MAP.get(strategy_name)

    if not strategy_class:
        logger.critical(f"Estrategia '{strategy_name}' no encontrada. Abortando.")
        return

    # Cargar dependencias de la estrategia
    # TODO: El régimen de mercado debe ser determinado dinámicamente en el futuro.
    # Por ahora, usamos 'Uptrend' como valor predeterminado para el backtest.
    weights = config_manager.get_weights_for_regime("Uptrend")
    similarity_threshold = config_manager.get_echo_similarity_threshold()
    echo_analyzer = EchoAnalyzer(similarity_threshold=similarity_threshold)
    ecosystem_analyzer = EcosystemAnalyzer()

    strategy_params = strategy_config.get("params", {})
    strategy_instance = strategy_class(
        weights=weights,
        echo_analyzer=echo_analyzer,
        ecosystem_analyzer=ecosystem_analyzer,
        **strategy_params
    )
    engine = AnalysisEngine(strategy=strategy_instance)

    # 2. Cargar el Océano del Pasado (Datos Históricos)
    # TODO: Hacer esta ruta configurable
    try:
        historical_data = pd.read_csv('shark_tank/data/bitcoin_2y.csv', index_col='datetime', parse_dates=True)
        # Renombrar columnas para consistencia con el resto del sistema
        historical_data.rename(columns={
            'openPriceUsd': 'Open', 'highPriceUsd': 'High',
            'lowPriceUsd': 'Low', 'closePriceUsd': 'Close', 'volume': 'Volume'
        }, inplace=True)
        logger.info("Columnas de datos históricos renombradas para consistencia.")

        # --- PARCHE TEMPORAL PARA ACELERAR EL BACKTEST ---
        # El bucle de backtest actual es ineficiente (recalcula todo en cada paso).
        # Para evitar el timeout, limitamos el historial a los últimos 250 puntos.
        # Esto debería ser suficiente para que se ejecute y genere resultados.
        historical_data = historical_data.tail(250)
        logger.info(f"Océano histórico CARGADO Y RECORTADO a {len(historical_data)} velas de datos para prueba.")
    except FileNotFoundError:
        logger.critical("Archivo de datos históricos no encontrado. La simulación no puede proceder.")
        return

    # 3. Bucle de Simulación de Caza
    for i in range(len(historical_data)):
        # Creamos un contexto de mercado que avanza en el tiempo
        current_market_slice = historical_data.iloc[:i+1]

        # Saltamos si no hay suficientes datos para los indicadores
        if len(current_market_slice) < 200: # Asumiendo una SMA máxima de 200
            continue

        market_context = MarketDataContext(current_market_slice, pair_symbol="BTCUSDT")

        # --- AQUÍ SE INYECTARÁ LA LÓGICA SENSORIAL COMPLETA EN FUTURAS FASES ---
        # Por ahora, usamos una señal técnica simple para probar el corazón.
        signals = {'technical': engine.get_technical_signal(market_context)}

        # Tomar la decisión de caza
        final_decision = engine.analyze(signals)

        if final_decision in ['LONG', 'SHORT']:
            entry_price = current_market_slice['Close'].iloc[-1]
            logger.info(f"[{current_market_slice.index[-1]}] DECISIÓN: {final_decision} | PRECIO: {entry_price}")

            # Simular la ejecución
            # TODO: Integrar PositionManager y un PositionSizer más robusto
            quantity = 0.1 # Cantidad fija para la prueba
            sim_broker.place_order(
                symbol="BTCUSDT",
                side="BUY" if final_decision == "LONG" else "SELL",
                order_type="MARKET",
                quantity=quantity,
                price=entry_price
            )
            # Registrar la intención de la operación
            record_trade(final_decision, 'PENDING', entry_price, quantity, signals, market_regime="BACKTEST")

    logger.info("--- PROTOCOLO DE CAZA SIMULADA COMPLETADO ---")

    # 4. Presentar el Informe de Batalla
    final_wallet = sim_broker._read_wallet()
    logger.info(f"RESULTADO FINAL DE LA CACERÍA: {final_wallet}")


if __name__ == "__main__":
    run_backtest()
