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
    Simulated broker supporting Futures logic (Leverage, Long/Short).
    Tracks positions and margin in a local JSON wallet.
    """

    def __init__(self, wallet_path: str = None, leverage: int = 1):
        logger.debug("Initializing SimulationBroker (Futures Mode)...")
        self.config_manager = ConfigManager()
        os.makedirs("data", exist_ok=True)

        if wallet_path:
            self.wallet_file = wallet_path
            os.makedirs(os.path.dirname(self.wallet_file), exist_ok=True)
        else:
            self.wallet_file = self.config_manager.get_simulation_wallet_path()

        # Get leverage from config or use default
        self.leverage = leverage or self.config_manager._get_config_value("leverage", 1)
        
        self._initialize_wallet()
        logger.debug(f"SimulationBroker initialized with wallet at {self.wallet_file} | Leverage: {self.leverage}x")

    def _read_wallet(self) -> Dict[str, Any]:
        try:
            with open(self.wallet_file, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _write_wallet(self, wallet_data: Dict[str, Any]):
        with open(self.wallet_file, 'w') as f:
            json.dump(wallet_data, f, indent=4)

    def _initialize_wallet(self):
        if not os.path.exists(self.wallet_file):
            sim_config = self.config_manager.get_simulation_mode_config()
            initial_balance = sim_config.get("initial_balance_usdt", 10000.0)
            wallet_data = {
                "usdt_balance": initial_balance,
                "positions": {}, # Futures positions: {symbol: {side, qty, entry_price, leverage, margin}}
                "assets": {}     # Spot assets (legacy/fallback)
            }
            self._write_wallet(wallet_data)
            logger.info(f"New simulated wallet created with {initial_balance} USDT.")
        else:
            # Upgrade legacy wallet if needed
            wallet = self._read_wallet()
            if "positions" not in wallet:
                wallet["positions"] = {}
                self._write_wallet(wallet)
            logger.info(f"Simulated wallet loaded from '{self.wallet_file}'.")

    def get_usdt_balance(self) -> float:
        wallet = self._read_wallet()
        return wallet.get("usdt_balance", 0.0)

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float, price: float = None) -> Dict[str, Any]:
        """
        Simulates opening or closing a Futures position.
        """
        if price is None:
            raise ValueError("Price is required for simulated Futures order.")

        wallet = self._read_wallet()
        usdt_balance = wallet.get("usdt_balance", 0.0)
        positions = wallet.get("positions", {})
        
        # Position Value = Qty * Price
        # Margin Required = Value / Leverage
        position_value = quantity * price
        margin_required = position_value / self.leverage

        if side.upper() in ['BUY', 'LONG_OPEN']:
            # Open LONG or Close SHORT
            # For simplicity, if a position exists, we close it first, then open new.
            # But the bot logic usually manages this. 
            # We'll treat BUY as "Open Long" if no position, or "Close Short" if short exists.
            
            if symbol in positions and positions[symbol]['side'] == 'SHORT':
                # CLOSE SHORT
                pos = positions[symbol]
                pnl = (pos['entry_price'] - price) * pos['quantity'] # Profit if price fell
                wallet["usdt_balance"] = usdt_balance + pos['margin'] + pnl
                del positions[symbol]
                logger.info(f"[SIM-FUTURES] SHORT Closed: {symbol} @ {price}. PnL: {pnl:.2f}. Balance: {wallet['usdt_balance']:.2f}")
            else:
                # OPEN LONG
                if usdt_balance < margin_required:
                    return {"status": "REJECTED", "message": "Insufficient margin"}
                
                wallet["usdt_balance"] = usdt_balance - margin_required
                positions[symbol] = {
                    "side": "LONG",
                    "quantity": quantity,
                    "entry_price": price,
                    "leverage": self.leverage,
                    "margin": margin_required,
                    "timestamp": time.time()
                }
                logger.info(f"[SIM-FUTURES] LONG Opened: {quantity} {symbol} @ {price}. Margin: {margin_required:.2f}")

        elif side.upper() in ['SELL', 'SHORT_OPEN']:
            # Open SHORT or Close LONG
            if symbol in positions and positions[symbol]['side'] == 'LONG':
                # CLOSE LONG
                pos = positions[symbol]
                pnl = (price - pos['entry_price']) * pos['quantity'] # Profit if price rose
                wallet["usdt_balance"] = usdt_balance + pos['margin'] + pnl
                del positions[symbol]
                logger.info(f"[SIM-FUTURES] LONG Closed: {symbol} @ {price}. PnL: {pnl:.2f}. Balance: {wallet['usdt_balance']:.2f}")
            else:
                # OPEN SHORT
                if usdt_balance < margin_required:
                    return {"status": "REJECTED", "message": "Insufficient margin"}
                
                wallet["usdt_balance"] = usdt_balance - margin_required
                positions[symbol] = {
                    "side": "SHORT",
                    "quantity": quantity,
                    "entry_price": price,
                    "leverage": self.leverage,
                    "margin": margin_required,
                    "timestamp": time.time()
                }
                logger.info(f"[SIM-FUTURES] SHORT Opened: {quantity} {symbol} @ {price}. Margin: {margin_required:.2f}")

        wallet["positions"] = positions
        self._write_wallet(wallet)

        return {
            "orderId": f"sim_fut_{int(time.time())}",
            "symbol": symbol,
            "side": side,
            "status": "FILLED"
        }

    def close_position(self, symbol: str) -> Dict[str, Any]:
        wallet = self._read_wallet()
        if symbol not in wallet.get("positions", {}):
            return {"error": "No open position for this symbol"}
        
        pos = wallet["positions"][symbol]
        side_to_close = 'SELL' if pos['side'] == 'LONG' else 'BUY'
        
        # We need current price
        from src.data.price_fetcher import get_live_price
        price = get_live_price(symbol) or pos['entry_price']
        
        return self.place_order(symbol, side_to_close, 'MARKET', pos['quantity'], price=price)

    def get_futures_account_info(self) -> Dict[str, Any]:
        """Returns a snapshot of the simulated futures account."""
        wallet = self._read_wallet()
        return {
            "total_balance": wallet.get("usdt_balance", 0.0),
            "positions": wallet.get("positions", {})
        }

    def place_sl_tp_order(self, symbol: str, side: str, quantity: float, stop_price: float, order_type: str) -> Dict[str, Any]:
        """
        Simulates registering a Stop Loss or Take Profit order.
        """
        logger.info(f"[SIMULATION] SL/TP registered: {order_type} {side} {quantity} {symbol} @ {stop_price}")
        return {"status": "FILLED", "orderId": f"sim_sltp_{int(time.time())}"}