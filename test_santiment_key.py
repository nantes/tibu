# test_santiment_key.py
import os
import san
from dotenv import load_dotenv

# Cargar la clave de API desde el archivo .env
load_dotenv()

# sanpy lee la clave automáticamente del entorno
api_key = os.getenv('SANTIMENT_API_KEY')

if not api_key:
    print("ERROR: SANTIMENT_API_KEY no encontrada en el entorno.")
else:
    print("Clave de API encontrada. Intentando conectar con Santiment...")
    try:
        # Realizar la consulta más simple posible
        btc_price = san.get(
            "price_usd",
            slug="bitcoin",
            from_date="2024-01-01",
            to_date="2024-01-02",
            interval="1d"
        )
        if not btc_price.empty:
            print("CONEXIÓN EXITOSA. Datos recibidos de Santiment:")
            print(btc_price)
        else:
            print("FALLO EN LA CONEXIÓN. No se recibieron datos, pero no hubo timeout.")
    except Exception as e:
        print(f"SE PRODUJO UNA EXCEPCIÓN: {e}")
