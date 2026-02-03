
import time
import logging
import sys
import traceback
from src.main import TiburonBot
from src.config.logger import setup_logger

# Configurar logger
setup_logger()
logger = logging.getLogger("FullTest10m")

def run_test():
    print("\n🦈 --- INICIANDO PRUEBA DE 10 MINUTOS (20 CICLOS) --- 🦈")
    print("Objetivo: Estabilidad total, Circuit Breaker, Visión y LLM.\n")
    
    bot = TiburonBot()
    target_slug = "bitcoin"
    
    for i in range(1, 21):
        print(f"\n🔄 [CICLO {i}/20] {time.strftime('%H:%M:%S')}")
        try:
            if bot.emergency_pause:
                print("🚨 BOT EN PAUSA DE EMERGENCIA (Cisne Negro).")
                # Simulamos que el usuario levanta la pausa después de 1 ciclo
                print("🛠️ Simulación: Usuario envía /resume")
                bot.emergency_pause = False
                continue

            bot._run_analysis_cycle(target_slug)
            
        except Exception as e:
            print(f"❌ ERROR EN CICLO {i}: {e}")
            traceback.print_exc()
            
        time.sleep(2) # Pausa mínima entre ciclos simulados

    print("\n✅ PRUEBA COMPLETADA.")

if __name__ == "__main__":
    run_test()
