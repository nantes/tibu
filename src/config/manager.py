# src/config/manager.py - GENOMA SUPERIOR (FASE 40)

import json
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

class ConfigManager:
    _instance = None
    _config = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            # Evento de nacimiento atómico: creación e inicialización ocurren aquí, una sola vez.
            cls._instance = super(ConfigManager, cls).__new__(cls)

            logger.info("Iniciando ConfigManager (Genoma Fase 40)...")

            try:
                # 1. Anclaje a la realidad con ruta absoluta.
                script_dir = Path(__file__).parent
                project_root = script_dir.parent.parent
                config_path = project_root / "config.json"
                logger.info(f"Anclaje a la realidad establecido. Leyendo configuración desde: {config_path}")

                # 2. Carga de la configuración.
                with open(config_path, 'r') as f:
                    cls._config = json.load(f)

                logger.info("Configuración cargada en la memoria inmutable.")
                logger.info("ConfigManager listo.")

            except Exception as e:
                logger.error(f"FALLO CATASTRÓFICO DURANTE EL NACIMIENTO DEL CONFIGMANAGER: {e}")
                raise

        return cls._instance

    def _get_config_value(self, key, default=None):
        if self._config is None:
            raise ValueError("La configuración no ha sido cargada. Fallo sistémico.")
        return self._config.get(key, default)

    # --- MÉTODOS GETTER ROBUSTOS ---

    def is_paper_trading_mode(self) -> bool:
        """Verifica si el modo de paper trading está activado."""
        return self._get_config_value("paper_trading_mode", False)

    def is_simulation_mode(self) -> bool:
        """Verifica si el modo de simulación está activado."""
        return self._get_config_value("simulation_mode", False)

    def get_database_path(self) -> str:
        return self._get_config_value("database_path", "data/tiburon_lair.db")

    def get_simulation_wallet_path(self) -> str:
        return self._get_config_value("simulation_wallet_path", "data/simulated_wallet.json")

    def get_assets_to_analyze(self) -> list:
        return self._get_config_value("assets_to_analyze", ["bitcoin"])

    # Añade aquí cualquier otro getter que necesites, siguiendo el mismo patrón.
