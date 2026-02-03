# src/config/manager.py - GENOMA SUPERIOR (FASE 40)

import json
import logging
import os
from pathlib import Path
from typing import Optional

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

                # 3. Carga de Prompts (Cerebro Verbal)
                prompts_path = project_root / "src" / "config" / "prompts.json"
                if prompts_path.exists():
                    with open(prompts_path, 'r', encoding='utf-8') as f:
                        cls._prompts = json.load(f)
                    logger.info(f"Prompts cargados desde: {prompts_path}")
                else:
                    cls._prompts = {}
                    logger.warning(f"No se encontró archivo de prompts en {prompts_path}. Usando memoria vacía.")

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

    def get_trading_mode(self) -> str:
        """
        Recupera el modo de trading: 'swing' (default) o 'intraday'.
        """
        return self._get_config_value("trading_mode", "swing").lower()

    def get_timeframes(self) -> dict:
        """
        Recupera la configuración de timeframes para el modo activo.
        """
        mode = self.get_trading_mode()
        timeframes = self._get_config_value("timeframes", {})
        return timeframes.get(mode, {"primary": "1d", "secondary": "1h"})

    def get_database_path(self) -> str:
        return self._get_config_value("database_path", "data/tiburon_lair.db")

    def get_simulation_wallet_path(self) -> str:
        return self._get_config_value("simulation_wallet_path", "data/simulated_wallet.json")

    def get_assets_to_analyze(self) -> list:
        return self._get_config_value("assets_to_analyze", ["bitcoin"])

    def get_target_slugs(self) -> list:
        """
        Recupera la lista de slugs de activos objetivo.
        Soporta 'target_slugs' (lista) o 'target_slug' (string único) para compatibilidad.
        """
        slugs = self._get_config_value("target_slugs")
        if slugs and isinstance(slugs, list):
            return slugs

        # Fallback to single slug
        single_slug = self.get_target_slug()
        if single_slug:
            return [single_slug]

        return []

    def get_echo_similarity_threshold(self) -> float:
        """Recupera el umbral de similitud para el EchoAnalyzer."""
        return self._get_config_value("echo_similarity_threshold", 0.8)

    def get_sentiment_config(self) -> dict:
        """Recupera la configuración específica del módulo de sentimiento."""
        return self._get_config_value("sentiment", {})

    def get_sentiment_fusion_weights(self) -> dict:
        """Recupera los pesos de fusión de sentimiento."""
        sentiment_config = self.get_sentiment_config()
        return sentiment_config.get("fusion_weights", {})

    def get_ecosystem_params(self) -> dict:
        """Recupera los parámetros para el EcosystemAnalyzer."""
        return self._get_config_value("ecosystem", {})

    def get_target_slug(self) -> str:
        """Recupera el slug del activo objetivo principal."""
        return self._get_config_value("target_slug", "")

    def get_symbol_mapping(self) -> dict:
        """Recupera el mapeo de símbolos de activos entre exchanges."""
        return self._get_config_value("asset_mapping", {})

    def get_full_cycle_interval(self) -> int:
        """Recupera el intervalo en segundos para el ciclo completo."""
        return self._get_config_value("full_cycle_interval_seconds", 1800)

    def get_light_cycle_interval(self) -> int:
        """Recupera el intervalo en segundos para el ciclo ligero."""
        return self._get_config_value("light_cycle_interval_seconds", 360)

    def is_light_cycle_enabled(self) -> bool:
        """Verifica si los ciclos ligeros están habilitados."""
        return self._get_config_value("light_cycle_enabled", False)

    def get_bybit_symbol(self, target_slug: str) -> Optional[str]:
        """
        Recupera el símbolo de Bybit para un slug de activo específico del mapeo de símbolos.
        Este es el dialecto de la caza para el sensor de Derivados.
        """
        symbol_map = self.get_symbol_mapping()
        asset_map = symbol_map.get(target_slug)
        if asset_map:
            return asset_map.get("bybit")
        logger.warning(f"No se encontró mapeo de símbolo de Bybit para el slug: {target_slug}")
        return None

    def get_mexc_symbol(self, target_slug: str) -> str:
        """Recupera el símbolo de MEXC para el slug del activo."""
        symbol_map = self.get_symbol_mapping()
        asset_map = symbol_map.get(target_slug, {})
        return asset_map.get("mexc", f"{target_slug.upper()}USDT")

    def get_satellite_config(self) -> dict:
        """Recupera la configuración para el SatelliteAnalyzer."""
        return self._get_config_value("satellite", {})

    def get_sma_periods(self) -> tuple[int, int]:
        """Devuelve los períodos para las medias móviles simple."""
        short_term = self._get_config_value("short_term_sma_period", 50)
        long_term = self._get_config_value("long_term_sma_period", 200)
        return short_term, long_term

    def get_threshold_pct(self) -> float:
        """Devuelve el umbral porcentual para la detección de régimen."""
        return self._get_config_value("threshold_pct", 0.05)

    def get_weights_for_regime(self, regime: str) -> dict:
        """
        Recupera los pesos de la estrategia para un régimen de mercado específico.
        Este es su instinto adaptativo.
        """
        all_weights = self._get_config_value("weights", {})
        # Devuelve los pesos para el régimen actual, o un diccionario vacío si no está definido.
        return all_weights.get(regime, {})

    def get_strategy_config(self) -> dict:
        """Devuelve la configuración específica de la estrategia desde el genoma."""
        return self._get_config_value('strategy', {})

    def get_fng_aggression_factor(self) -> float:
        """
        Recupera el factor que modula la agresividad basado en el índice Fear & Greed.
        Este es el control de su furia.
        """
        return self._get_config_value("fng_aggression_factor", 0.5)

    def get_target_cashtag(self) -> str:
        """Convenience method for the main target cashtag."""
        slug = self.get_target_slug()
        return self.get_cashtag(slug)

    def get_cashtag(self, target_slug: str) -> str:
        """
        Recupera el cashtag del activo objetivo (ej: $BTC).
        Este es su nombre de guerra.
        """
        symbol_map = self.get_symbol_mapping()
        asset_map = symbol_map.get(target_slug, {})
        return asset_map.get("cashtag", f"${target_slug.upper()}")

    def get_stocktwits_symbol(self, target_slug: str) -> str:
        """Recupera el símbolo de Stocktwits para el slug del activo."""
        symbol_map = self.get_symbol_mapping()
        asset_map = symbol_map.get(target_slug, {})
        return asset_map.get("stocktwits", f"{target_slug.upper()}.X")

    def get_volatility_min_threshold(self) -> float:
        """Recupera el umbral mínimo de volatilidad."""
        return self._get_config_value("volatility_min_threshold_pct", 0.005)

    def get_volatility_max_threshold(self) -> float:
        """Recupera el umbral máximo de volatilidad."""
        return self._get_config_value("volatility_max_threshold_pct", 0.05)

    def get_atr_length(self) -> int:
        """Recupera la longitud del período para el ATR."""
        return self._get_config_value("atr_length", 14)

    def get_stop_loss_pct(self) -> float:
        """Recupera el porcentaje de stop loss."""
        return self._get_config_value("stop_loss_pct", 0.02)

    def get_take_profit_pct(self) -> float:
        """Recupera el porcentaje de take profit."""
        return self._get_config_value("take_profit_pct", 0.04)

    def use_dynamic_risk(self) -> bool:
        """Verifica si se debe usar riesgo dinámico basado en ATR."""
        return self._get_config_value("use_dynamic_risk", False)

    def get_sl_atr_multiplier(self) -> float:
        """Recupera el multiplicador de ATR para el Stop Loss."""
        return self._get_config_value("sl_atr_multiplier", 2.0)

    def get_tp_atr_multiplier(self) -> float:
        """Recupera el multiplicador de ATR para el Take Profit."""
        return self._get_config_value("tp_atr_multiplier", 4.0)

    def get_risk_pct(self) -> float:
        """Recupera el porcentaje de riesgo por operación."""
        return self._get_config_value("risk_per_trade_pct", 0.01)

    def get_microstructure_config(self) -> dict:
        """Recupera la configuración para el análisis de microestructura."""
        return self._get_config_value("microstructure", {})

    def get_learning_rate(self) -> float:
        """
        Recupera la tasa de aprendizaje para el optimizador de estrategias.
        Esta es la velocidad a la que evoluciona.
        """
        return self._get_config_value("learning_rate", 0.01)

    def get_simulation_mode_config(self) -> dict:
        """Recupera la configuración específica del modo de simulación."""
        return self._get_config_value("simulation_mode_config", {})

    def get_mexc_recv_window(self) -> int:
        """Recupera la ventana de recepción para las solicitudes a MEXC."""
        return self._get_config_value("mexc_recv_window", 5000)

    def get_sensory_health_threshold(self) -> float:
        """Recupera el umbral de salud sensorial mínima para operar."""
        return self._get_config_value("sensory_health_threshold", 0.5)

    def get_circuit_breaker_failure_threshold(self) -> float:
        """Recupera el porcentaje máximo de fallos permitidos antes de abortar el ciclo."""
        return self._get_config_value("circuit_breaker_failure_threshold", 0.3)

    def get_circuit_breaker_cooldown(self) -> int:
        """Recupera el tiempo de espera (en segundos) tras activar el Circuit Breaker."""
        return self._get_config_value("circuit_breaker_cooldown_seconds", 300)

    def get_notifications_config(self) -> dict:
        """Recupera la configuración de notificaciones."""
        return self._get_config_value("notifications", {})

    def get_telegram_config(self) -> dict:
        """Recupera la configuración específica de Telegram."""
        notifications = self.get_notifications_config()
        return notifications.get("telegram", {
            "enabled": False,
            "bot_token": "",
            "chat_id": ""
        })

    def get_discord_config(self) -> dict:
        """Recupera la configuración específica de Discord."""
        notifications = self.get_notifications_config()
        return notifications.get("discord", {
            "enabled": False,
            "webhook_url": ""
        })

    def get_llm_config(self) -> dict:
        """Recupera la configuración para el Cerebro Profundo (LLM)."""
        return self._get_config_value("llm", {"model": "llama3", "enabled": True})

    def get_prompt(self, key: str, default_text: str = "") -> str:
        """
        Recupera una plantilla de prompt por su clave.
        Permite la evolución del lenguaje del agente.
        """
        if getattr(self, '_prompts', None) is None:
            logger.warning("Intento de acceso a prompts antes de inicialización.")
            return default_text
        return self._prompts.get(key, default_text)

    def get_whale_alert_config(self) -> dict:
        """Recupera la configuración para la integración de Whale Alert."""
        return self._get_config_value("whale_alert", {
            "enabled": True,
            "min_value_usd": 500000,
            "fetch_interval_seconds": 3600
        })

    def get_optimized_parameters(self, regime: str) -> dict:
        """Recupera los parámetros optimizados para un régimen específico."""
        optimized = self._get_config_value("optimized_parameters", {})
        return optimized.get(regime, {})

    def save_weights(self, regime: str, new_weights: dict):
        """
        Guarda los nuevos pesos calculados en el archivo config.json.
        Este es el acto de aprendizaje permanente.
        """
        logger.info(f"Guardando nuevos pesos para el régimen '{regime}' en config.json...")
        all_weights = self._get_config_value("weights", {})
        all_weights[regime] = new_weights

        self._config["weights"] = all_weights

        # --- SANITIZATION STEP ---
        # Ensure we don't save injected runtime objects in strategy params
        if "strategy" in self._config and "params" in self._config["strategy"]:
            params = self._config["strategy"]["params"]
            keys_to_remove = []
            for k, v in params.items():
                if not isinstance(v, (str, int, float, bool, list, dict, type(None))):
                    keys_to_remove.append(k)
            
            for k in keys_to_remove:
                logger.warning(f"Sanitizing config: Removing runtime object '{k}' from strategy params before save.")
                del params[k]
        # -------------------------

        script_dir = Path(__file__).parent
        project_root = script_dir.parent.parent
        config_path = project_root / "config.json"

        try:
            with open(config_path, 'w') as f:
                json.dump(self._config, f, indent=4)
            logger.info("config.json actualizado con éxito.")
        except Exception as e:
            logger.error(f"Error al guardar config.json: {e}")

    def save_llm_roles(self, new_roles: dict):
        """
        Updates the 'agent_roles' configuration in the 'llm' section and persists it to config.json.
        This enables Dynamic Role Evolution.
        """
        logger.info("Updating LLM Agent Roles in config.json...")

        llm_config = self._get_config_value("llm", {})
        llm_config["agent_roles"] = new_roles

        # Update internal state
        self._config["llm"] = llm_config

        # --- SANITIZATION STEP ---
        if "strategy" in self._config and "params" in self._config["strategy"]:
            params = self._config["strategy"]["params"]
            keys_to_remove = []
            for k, v in params.items():
                if not isinstance(v, (str, int, float, bool, list, dict, type(None))):
                    keys_to_remove.append(k)
            for k in keys_to_remove:
                del params[k]
        # -------------------------

        # Persist to file
        script_dir = Path(__file__).parent
        project_root = script_dir.parent.parent
        config_path = project_root / "config.json"

        try:
            with open(config_path, 'w') as f:
                json.dump(self._config, f, indent=4)
            logger.info("LLM Roles updated successfully in config.json.")
        except Exception as e:
            logger.error(f"Error saving LLM roles to config.json: {e}")

    def save_optimized_parameters(self, regime: str, params: dict):
        """
        Saves the optimized parameters (e.g. rsi_len) for a specific regime in config.json.
        This enables Adaptive Strategy Selection.
        Filters out non-serializable objects to prevent config corruption.
        """
        logger.info(f"Saving optimized parameters for regime '{regime}' in config.json...")

        # Filter out known non-serializable keys or complex objects
        safe_params = {}
        for k, v in params.items():
            if k in ['echo_analyzer', 'ecosystem_analyzer', 'weights']: 
                continue # Skip injected dependencies and weights (managed separately)
            if isinstance(v, (str, int, float, bool, list, dict, type(None))):
                safe_params[k] = v
            else:
                logger.warning(f"Skipping non-serializable parameter '{k}' of type {type(v)} during save.")

        optimized_params = self._get_config_value("optimized_parameters", {})
        optimized_params[regime] = safe_params

        self._config["optimized_parameters"] = optimized_params

        script_dir = Path(__file__).parent
        project_root = script_dir.parent.parent
        config_path = project_root / "config.json"

        try:
            with open(config_path, 'w') as f:
                json.dump(self._config, f, indent=4)
            logger.info("config.json updated with optimized parameters.")
        except Exception as e:
            logger.error(f"Error saving optimized parameters to config.json: {e}")

    def get_parameter_optimization_interval_hours(self) -> int:
        """
        Retrieves the interval (in hours) for running strategy parameter optimization.
        """
        return self._get_config_value("parameter_optimization_interval_hours", 24)

    def get_last_parameter_optimization_timestamp(self) -> float:
        """
        Retrieves the timestamp of the last parameter optimization run.
        """
        return self._get_config_value("last_parameter_optimization_timestamp", 0.0)

    def save_last_parameter_optimization_timestamp(self, timestamp: float):
        """
        Saves the timestamp of the completed parameter optimization to config.json.
        """
        self._config["last_parameter_optimization_timestamp"] = timestamp

        # --- SANITIZATION STEP ---
        if "strategy" in self._config and "params" in self._config["strategy"]:
            params = self._config["strategy"]["params"]
            keys_to_remove = []
            for k, v in params.items():
                if not isinstance(v, (str, int, float, bool, list, dict, type(None))):
                    keys_to_remove.append(k)
            for k in keys_to_remove:
                del params[k]
        # -------------------------

        script_dir = Path(__file__).parent
        project_root = script_dir.parent.parent
        config_path = project_root / "config.json"

        try:
            with open(config_path, 'w') as f:
                json.dump(self._config, f, indent=4)
        except Exception as e:
            logger.error(f"Error saving last parameter optimization timestamp: {e}")

    # Añade aquí cualquier otro getter que necesites, siguiendo el mismo patrón.
