
import os
import sys
import logging
import pandas as pd
from src.main import TiburonBot
from src.config.logger import setup_logger

setup_logger()
logger = logging.getLogger("IntegrationTest")

def test_full_predator_cycle():
    print("\n--- 🦈 TEST DE CICLO PREDADOR COMPLETO (VISIÓN 30%) 🦈 ---")
    bot = TiburonBot()
    
    # Forzamos un solo ciclo para el asset principal
    slug = bot.config_manager.get_target_slug()
    print(f"🎯 Iniciando ciclo de ataque para: {slug.upper()}")
    
    try:
        # Ejecutamos la lógica interna de un ciclo
        success = bot._run_analysis_cycle(slug)
        if success:
            print("\n✅ Ciclo completado exitosamente.")
        else:
            print("\n⚠️ El ciclo terminó sin ejecutar acción (posiblemente por falta de datos o posición abierta).")
            
    except Exception as e:
        print(f"\n❌ Error durante el ciclo: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_full_predator_cycle()
