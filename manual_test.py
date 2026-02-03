import logging
import sys
from unittest.mock import MagicMock

# Configurar logging basico para ver la salida
logging.basicConfig(level=logging.INFO)

# Mockear dependencias externas para poder importar src.main
sys.modules['src.data.santiment_fetcher'] = MagicMock()
sys.modules['src.derivatives.bybit_fetcher'] = MagicMock()
# sys.modules['src.data.price_fetcher'] = MagicMock() # Necesitamos este real o mockeado funcional
sys.modules['src.data.mexc_fetcher'] = MagicMock()
# No mockeamos src.main ni src.broker.simulation_broker para probar la logica real

from src.main import TiburonBot
from src.broker.simulation_broker import SimulationBroker

# Setup manual
bot = TiburonBot()
bot.telegram_bot = MagicMock() # Mockear solo el envio

# Inyectar broker simulado
bot.broker = SimulationBroker()
# Escribir cartera dummy
bot.broker._write_wallet({"usdt_balance": 5000.0, "assets": {"BTC": 0.5}})

print("\n--- PROBANDO COMANDO /balance ---")
bot._handle_telegram_command('/balance', [], '123')

# Ver que se intento enviar
print("\n--- MENSAJE ENVIADO ---")
if bot.telegram_bot.send_message.called:
    args = bot.telegram_bot.send_message.call_args[0]
    print(args[0])
else:
    print("NO SE ENVIO NADA")
