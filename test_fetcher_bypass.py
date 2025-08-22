# test_fetcher_bypass.py
import os
from dotenv import load_dotenv
from src.data_fetcher import get_all_metrics

print("--- INICIANDO PRUEBA DE BYPASS DEL DATA FETCHER ---")

# Cargar variables de entorno desde .env
load_dotenv()
api_key = os.getenv('SANTIMENT_API_KEY')

if not api_key:
    print("ERROR FATAL: SANTIMENT_API_KEY no encontrada. Asegúrate de que .env está configurado.")
else:
    print("Clave de API cargada correctamente.")
    print("Intentando llamar a get_all_metrics() directamente...")

    try:
        # Llama a la función directamente con un slug conocido
        # Esta es la misma función que se cuelga en main.py
        all_data = get_all_metrics(slug="bitcoin")

        if all_data and not all(value is None for value in all_data.values()):
            print("\n--- ¡ÉXITO! ---")
            print("La función get_all_metrics() se ha ejecutado con éxito de forma aislada.")
            print("Datos recibidos:")
            # Imprime las claves para confirmar que se recibieron varios tipos de métricas
            print(all_data.keys())
        else:
            print("\n--- FALLO ---")
            print("La función se ejecutó pero no devolvió datos. Revisa la lógica interna de get_all_metrics.")

    except Exception as e:
        print(f"\n--- EXCEPCIÓN FATAL DURANTE LA EJECUCIÓN ---")
        print(f"La función get_all_metrics() falló con una excepción: {e}")

print("\n--- PRUEBA DE BYPASS FINALIZADA ---")
