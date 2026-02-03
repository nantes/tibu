import unittest
from unittest.mock import MagicMock, patch
import logging
import sys
from unittest.mock import Mock

logging.disable(logging.CRITICAL)

# Mock modules
sys.modules['src.config.logger'] = Mock()
sys.modules['src.config.manager'] = Mock()
# ... (rest of mocks unnecessary if we patch ConfigManager properly) ...
# Actually, since main.py imports ConfigManager at module level, we need to mock it in sys.modules OR patch it.
# But main.py does 'from src.config.manager import ConfigManager'.
# Let's just mock everything to be safe and fast.
for mod in ['src.data.santiment_fetcher', 'src.derivatives.bybit_fetcher', 'src.data.price_fetcher', 
            'src.data.mexc_fetcher', 'src.database.manager', 'src.data.context', 'src.analysis', 
            'src.strategies', 'src.derivatives.analyzer', 'src.signals.derivatives', 'src.sentiment.analyzer',
            'src.signals.echo', 'src.correlation.analyzer', 'src.signals.onchain', 'src.signals.microstructure',
            'src.microstructure.analyzer', 'src.signals.vision', 'src.signals.satellite', 'src.signals.whale_alert',
            'src.signals.llm_analysis', 'src.fear_greed.fetcher', 'src.signals.fear_greed', 'src.onchain.analyzer',
            'src.volatility.analyzer', 'src.broker.mexc_client', 'src.broker.simulation_broker', 
            'src.risk.position_sizer', 'src.broker.position_manager', 'src.learning.meta_agent', 
            'src.trade_recorder.recorder', 'src.trade_recorder.performance_analyzer', 'src.market_regime.detector', 
            'src.utils.performance_monitor', 'src.notification.telegram_bot', 'src.notification.discord_bot', 
            'src.utils.neural']:
    sys.modules[mod] = Mock()

from src.main import TiburonBot
from src.broker import simulation_broker
class MockSimulationBroker:
    pass
simulation_broker.SimulationBroker = MockSimulationBroker

class TestTelegramCommand(unittest.TestCase):
    def setUp(self):
        # Patch ConfigManager BEFORE instantiation
        with patch('src.main.ConfigManager') as MockConfigManager:
            # Setup ConfigManager mock instance
            mock_config_instance = MockConfigManager.return_value
            mock_config_instance.get_target_slugs.return_value = [] # Fix iteration error
            mock_config_instance.get_microstructure_config.return_value = {}
            mock_config_instance.get_llm_config.return_value = {}
            mock_config_instance.get_telegram_config.return_value = {}
            mock_config_instance.get_discord_config.return_value = {}
            mock_config_instance.get_satellite_config.return_value = {}
            mock_config_instance.get_whale_alert_config.return_value = {}
            mock_config_instance.is_simulation_mode.return_value = True # For our test logic
            mock_config_instance.get_simulation_mode_config.return_value = {"initial_balance_usdt": 10000.0}

            self.bot = TiburonBot()
            self.bot.config_manager = mock_config_instance # Ensure it's attached
        
        self.bot.telegram_bot = MagicMock()
        
        # Setup broker
        self.bot.broker = MockSimulationBroker()
        self.bot.broker._read_wallet = MagicMock(return_value={
            "usdt_balance": 5000.0,
            "assets": {"BTC": 0.1}
        })
        
        # Mock get_live_price in main
        self.patcher = patch('src.main.get_live_price')
        self.mock_get_price = self.patcher.start()
        self.mock_get_price.return_value = 50000.0

    def tearDown(self):
        self.patcher.stop()

    def test_balance_command(self):
        print("Testing /balance command...")
        self.bot._handle_telegram_command('/balance', [], '123')
        
        # Assert message was sent
        self.bot.telegram_bot.send_message.assert_called()
        
        args, _ = self.bot.telegram_bot.send_message.call_args
        message = args[0]
        
        print("\n--- Response ---")
        print(message)
        print("----------------\n")
        
        self.assertIn("CARTERA DEL TIBURÓN", message)
        self.assertNotIn("Comando no reconocido", message)

if __name__ == '__main__':
    unittest.main()
