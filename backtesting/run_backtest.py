import pandas as pd
from backtesting import Backtest, Strategy

# Cargar los datos desde el archivo CSV
data_path = "backtesting/data/bitcoin_2y.csv"
try:
    data = pd.read_csv(data_path, index_col=0, parse_dates=True)
except FileNotFoundError:
    print(f"Error: El archivo de datos no se encontró en {data_path}")
    print("Por favor, ejecute primero 'python backtesting/fetch_data.py' para descargar los datos.")
    exit()

# Renombrar columnas para que coincidan con las expectativas de backtesting.py
# El DataFrame de Santiment tiene las columnas 'openPriceUsd', 'highPriceUsd', 'lowPriceUsd', 'closePriceUsd', 'volume'.
# backtesting.py espera 'Open', 'High', 'Low', 'Close', 'Volume'.
data.rename(columns={
    'openPriceUsd': 'Open',
    'highPriceUsd': 'High',
    'lowPriceUsd': 'Low',
    'closePriceUsd': 'Close',
    'volume': 'Volume'
}, inplace=True)


# Definir la clase de la estrategia
class TiburonStrategy(Strategy):
    def init(self):
        # Método esqueleto vacío
        pass

    def next(self):
        # Método esqueleto vacío
        pass

# Instanciar el backtest
# Asegúrate de que el DataFrame no esté vacío y tenga las columnas correctas
if not data.empty and all(col in data.columns for col in ['Open', 'High', 'Low', 'Close', 'Volume']):
    bt = Backtest(data, TiburonStrategy, cash=10000, commission=.002)

    # Ejecutar el backtest
    stats = bt.run()

    # Imprimir las estadísticas y generar el gráfico
    print(stats)
    bt.plot()
else:
    print("El DataFrame está vacío o le faltan las columnas requeridas (Open, High, Low, Close, Volume).")
    print("Asegúrese de que el archivo CSV se haya generado correctamente y contenga los datos esperados.")
