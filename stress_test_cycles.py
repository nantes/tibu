
import time
import logging
import sys
import traceback
from src.main import TiburonBot
from src.config.logger import setup_logger

# Configurar logger para ver todo
setup_logger()
logger = logging.getLogger("StressTest")

def run_stress_test():
    print("\n🦈 --- INICIANDO PRUEBA DE ESTRÉS (5 CICLOS) --- 🦈")
    print("Objetivo: Verificar estabilidad de Memoria, Visión y DB bajo carga.\n")
    
    start_time = time.time()
    bot = TiburonBot()
    target_slug = "bitcoin"
    
    success_count = 0
    failure_count = 0
    
    for i in range(1, 6):
        cycle_start = time.time()
        print(f"\n🔄 [CICLO {i}/5] Iniciando...")
        
        try:
            # Forzamos el ciclo de análisis
            # Nota: Esto invoca Moondream, Qwen, Base de Datos, etc.
            result = bot._run_analysis_cycle(target_slug)
            
            if result:
                print(f"✅ [CICLO {i}] Completado en {time.time() - cycle_start:.2f}s")
                success_count += 1
            else:
                print(f"⚠️ [CICLO {i}] Finalizó sin acción (posiblemente filtro de volatilidad o falta de datos).")
                success_count += 1 # Cuenta como éxito técnico si no explotó
                
        except Exception as e:
            print(f"❌ [CICLO {i}] FALLÓ: {e}")
            traceback.print_exc()
            failure_count += 1
            
        # Pequeña pausa para no saturar la API local de Ollama si no es necesario
        time.sleep(1)

    total_time = time.time() - start_time
    print(f"\n📊 --- RESULTADOS ---")
    print(f"Tiempo Total: {total_time:.2f}s")
    print(f"Promedio por ciclo: {total_time/5:.2f}s")
    print(f"Éxitos: {success_count}")
    print(f"Fallos: {failure_count}")
    
    if failure_count > 0:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    run_stress_test()
