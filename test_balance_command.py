import logging
import sys
import os
import json
from unittest.mock import MagicMock

# Configurar logging basico
logging.basicConfig(level=logging.INFO)

# Mockear dependencias externas que no necesitamos reales
sys.modules['src.data.santiment_fetcher'] = MagicMock()
sys.modules['src.derivatives.bybit_fetcher'] = MagicMock()
sys.modules['src.data.mexc_fetcher'] = MagicMock()
sys.modules['src.data.price_fetcher'] = MagicMock()
sys.modules['src.data.price_fetcher'].get_live_price.return_value = 50000.0

# Importar clases reales
from src.main import TiburonBot
from src.broker.simulation_broker import SimulationBroker
from src.config.manager import ConfigManager

# Crear wallet temporal para el test
test_wallet_path = "data/test_wallet.json"
with open(test_wallet_path, 'w') as f:
    json.dump({"usdt_balance": 5000.0, "assets": {"BTC": 0.5}}, f)

# Forzar configuración de simulación
class TestConfigManager(ConfigManager):
    def is_simulation_mode(self):
        return True
    def get_simulation_mode_config(self):
        return {"initial_balance_usdt": 10000.0}
    def get_simulation_wallet_path(self):
        return test_wallet_path

# Instanciar bot
bot = TiburonBot()
bot.config_manager = TestConfigManager() # Inyectar config de test
bot.telegram_bot = MagicMock() # Mockear solo el envío

# Inyectar broker real (simulado) con wallet de test
bot.broker = SimulationBroker(wallet_path=test_wallet_path)

print("\n--- EJECUTANDO TEST DE COMANDO /balance ---")
bot._handle_telegram_command('/balance', [], '123')

print("\n--- RESULTADO ---")
if bot.telegram_bot.send_message.called:
    args = bot.telegram_bot.send_message.call_args[0]
    msg = args[0]
    print(msg)
    
    if "CARTERA DEL TIBURÓN" in msg and "BTC" in msg:
        print("\n✅ TEST PASADO: El comando funciona correctamente.")
    else:
        print("\n❌ TEST FALLIDO: El mensaje no contiene la información esperada.")
else:
    print("\n❌ TEST FALLIDO: No se envió ningún mensaje.")

# Limpieza
if os.path.exists(test_wallet_path):
    os.remove(test_wallet_path)
