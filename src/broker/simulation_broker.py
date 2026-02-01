import json
import os
import logging
from typing import Dict, Any, Optional
import time

from src.broker.base import BaseBroker
from src.config.manager import ConfigManager

logger = logging.getLogger(__name__)

class SimulationBroker(BaseBroker):
    """
    Una implementación de broker simulado que opera con una cartera local en un archivo JSON.
    Permite el backtesting y la simulación sin interactuar con un exchange real.
    """

    def __init__(self, wallet_path: str = None):
        """
        Inicializa el broker simulado. Carga la configuración y prepara la cartera fantasma.

        :param wallet_path: Ruta opcional para el archivo de cartera. Si no se provee, usa la config.
        """
        logger.debug("Initializing SimulationBroker...")
        self.config_manager = ConfigManager()
        # Asegurarse de que el directorio de datos existe
        os.makedirs("data", exist_ok=True)

        if wallet_path:
            self.wallet_file = wallet_path
            # Ensure directory for custom wallet path exists
            os.makedirs(os.path.dirname(self.wallet_file), exist_ok=True)
        else:
            self.wallet_file = self.config_manager.get_simulation_wallet_path()

        self._initialize_wallet()
        logger.debug(f"SimulationBroker initialized with wallet at {self.wallet_file}")

    def _read_wallet(self) -> Dict[str, Any]:
        """Lee la cartera desde el archivo JSON."""
        try:
            with open(self.wallet_file, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _write_wallet(self, wallet_data: Dict[str, Any]):
        """Escribe los datos de la cartera en el archivo JSON."""
        with open(self.wallet_file, 'w') as f:
            json.dump(wallet_data, f, indent=4)

    def _initialize_wallet(self):
        """
        Crea o carga la cartera simulada. Si no existe, la inicializa
        con el saldo de la configuración. Si existe, simplemente la carga.
        """
        if not os.path.exists(self.wallet_file):
            sim_config = self.config_manager.get_simulation_mode_config()
            initial_balance = sim_config.get("initial_balance_usdt", 10000.0) # Default a 10000 si no está en config
            wallet_data = {
                "usdt_balance": initial_balance,
                "assets": {}
            }
            self._write_wallet(wallet_data)
            logger.info(f"Cartera simulada no encontrada. Se ha creado una nueva en '{self.wallet_file}' con un saldo inicial de {initial_balance} USDT.")
        else:
            logger.info(f"Cartera simulada encontrada. Cargando desde '{self.wallet_file}'.")


    def get_usdt_balance(self) -> float:
        """
        Recupera el saldo de USDT disponible en la cartera simulada.
        """
        wallet = self._read_wallet()
        return wallet.get("usdt_balance", 0.0)

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float, price: float = None) -> Dict[str, Any]:
        """
        Simula la colocación de una orden, actualizando la cartera local.
        """
        if price is None:
            logger.error("El precio es requerido para simular una orden.")
            raise ValueError("El precio es requerido para simular una orden.")

        wallet = self._read_wallet()
        usdt_balance = wallet.get("usdt_balance", 0.0)
        assets = wallet.get("assets", {})
        cost = quantity * price

        asset_name = symbol.replace("USDT", "")

        if side.upper() == 'BUY':
            if usdt_balance < cost:
                logger.warning(f"[SIMULATION] Saldo insuficiente para comprar {quantity} de {symbol}. Saldo: {usdt_balance}, Costo: {cost}")
                return {"status": "REJECTED", "message": "Insufficient balance"}

            wallet["usdt_balance"] = usdt_balance - cost
            assets[asset_name] = assets.get(asset_name, 0.0) + quantity
            logger.info(f"[SIMULATION] Compra ejecutada: {quantity} de {symbol} a {price}. Costo: {cost}. Nuevo saldo USDT: {wallet['usdt_balance']}")

        elif side.upper() == 'SELL':
            if asset_name not in assets or assets[asset_name] < quantity:
                logger.warning(f"[SIMULATION] No hay suficientes activos para vender {quantity} de {symbol}. Activos disponibles: {assets.get(asset_name, 0)}")
                return {"status": "REJECTED", "message": "Insufficient assets"}

            wallet["usdt_balance"] = usdt_balance + cost
            assets[asset_name] -= quantity
            if assets[asset_name] == 0:
                del assets[asset_name]
            logger.info(f"[SIMULATION] Venta ejecutada: {quantity} de {symbol} a {price}. Ingreso: {cost}. Nuevo saldo USDT: {wallet['usdt_balance']}")

        else:
            logger.error(f"Lado de la orden desconocido: {side}")
            return {"status": "ERROR", "message": "Unknown order side"}

        wallet["assets"] = assets
        self._write_wallet(wallet)

        return {
            "orderId": f"sim_{int(time.time())}",
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
            "price": price,
            "status": "FILLED"
        }

    def place_sl_tp_order(self, symbol: str, side: str, quantity: float, stop_price: float, order_type: str) -> Dict[str, Any]:
        """
        Simula la colocación de una orden de Stop Loss o Take Profit.
        En la simulación, esto podría simplemente registrar la intención, ya que no hay un
        mercado en vivo para monitorear el precio.
        """
        logger.info(f"[SIMULATION] Intención de orden SL/TP registrada: {order_type} {side} {quantity} {symbol} @ {stop_price}")
        return {
            "status": "SIMULATED",
            "message": "Stop Loss/Take Profit order intention registered."
        }
