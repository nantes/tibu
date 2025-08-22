import pandas as pd
from backtesting import Strategy
from backtesting.lib import Backtest, FractionalBacktest
import pandas_ta as ta
import sys
import os

# Añadir el directorio raíz del proyecto a sys.path
# Esto es necesario para que Python pueda encontrar el módulo `src`
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.analysis import AnalysisEngine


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
    # --- Parámetros de la Estrategia ---
    weights = {'technical': 1.0}
    confluence_threshold = 0.7

    def init(self):
        """
        Inicializa la estrategia. Se llama una vez al principio.
        """
        # 1. Instanciar el motor de análisis con los parámetros de la estrategia
        self.engine = AnalysisEngine(
            weights=self.weights,
            confluence_threshold=self.confluence_threshold
        )

        # 2. Inicializar los indicadores técnicos que la estrategia utilizará
        # La función self.I() envuelve un indicador y se asegura de que se calcule
        # dinámicamente para cada punto de datos.
        self.sma50 = self.I(ta.sma, pd.Series(self.data.Close), 50)
        self.rsi = self.I(ta.rsi, pd.Series(self.data.Close), 14)

        # Para las Bandas de Bollinger, definimos cada línea (banda) como un indicador separado
        # para que `backtesting.py` pueda manejarlas correctamente. Esto es menos eficiente
        # ya que calcula bbands dos veces, pero es la forma más robusta.
        self.bbl = self.I(lambda x: ta.bbands(close=pd.Series(x), length=20)['BBL_20_2.0'], self.data.Close)
        self.bbu = self.I(lambda x: ta.bbands(close=pd.Series(x), length=20)['BBU_20_2.0'], self.data.Close)


    def next(self):
        """
        Define la lógica de la estrategia para cada paso de tiempo (vela).
        """
        # Obtener el precio de cierre más reciente
        latest_close = self.data.Close[-1]

        # --- Replicar la lógica de get_technical_signal ---
        buy_signals = 0
        sell_signals = 0

        # 1. Trend Signal (SMA)
        if latest_close > self.sma50[-1]:
            buy_signals += 1
        elif latest_close < self.sma50[-1]:
            sell_signals += 1

        # 2. Momentum Signal (RSI)
        if self.rsi[-1] < 30:
            buy_signals += 1
        elif self.rsi[-1] > 70:
            sell_signals += 1

        # 3. Volatility Signal (Bollinger Bands)
        if latest_close <= self.bbl[-1]:
            buy_signals += 1
        elif latest_close >= self.bbu[-1]:
            sell_signals += 1

        # --- Confluence Check ---
        technical_signal = 0
        if buy_signals >= 2:
            technical_signal = 1
        elif sell_signals >= 2:
            technical_signal = -1

        # --- Llamada al Analysis Engine ---
        # En esta implementación, solo usamos la señal técnica.
        final_decision = self.engine.analyze({'technical': technical_signal})

        # --- Lógica de Trading ---
        # Con FractionalBacktest, no es necesario especificar el tamaño,
        # ya que puede manejar tamaños de orden fraccionales.
        if final_decision == 'LONG' and not self.position:
            self.buy()
        elif final_decision == 'SHORT' and not self.position:
            self.sell()
        elif final_decision == 'NEUTRAL' and self.position:
            self.position.close()

# Instanciar el backtest
# Usamos FractionalBacktest para permitir operar con tamaños de posición fraccionales,
# lo cual es crucial para activos de alto precio como Bitcoin con un capital inicial modesto.
if not data.empty and all(col in data.columns for col in ['Open', 'High', 'Low', 'Close', 'Volume']):
    bt = FractionalBacktest(data, TiburonStrategy, cash=10000, commission=.002)

    # Ejecutar el backtest
    stats = bt.run()

    # Imprimir las estadísticas y generar el gráfico
    print(stats)
    bt.plot()
else:
    print("El DataFrame está vacío o le faltan las columnas requeridas (Open, High, Low, Close, Volume).")
    print("Asegúrese de que el archivo CSV se haya generado correctamente y contenga los datos esperados.")
