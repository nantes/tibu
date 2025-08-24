import pandas as pd
from backtesting import Strategy
from backtesting.lib import Backtest, FractionalBacktest
import pandas_ta as ta
import sys
import os
import argparse
import sqlite3

# Añadir el directorio raíz del proyecto a sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.analysis import AnalysisEngine

def load_data(source='csv'):
    """
    Carga los datos desde la fuente especificada (csv o db).
    """
    if source == 'csv':
        data_path = "shark_tank/data/bitcoin_2y.csv"
        try:
            data = pd.read_csv(data_path, index_col=0, parse_dates=True)
        except FileNotFoundError:
            print(f"Error: El archivo de datos no se encontró en {data_path}")
            print("Por favor, ejecute primero 'python backtesting/fetch_data.py' para descargar los datos.")
            exit()
        # Renombrar columnas para que coincidan con las expectativas de backtesting.py
        data.rename(columns={
            'openPriceUsd': 'Open',
            'highPriceUsd': 'High',
            'lowPriceUsd': 'Low',
            'closePriceUsd': 'Close',
            'volume': 'Volume'
        }, inplace=True)
    elif source == 'db':
        db_path = "tiburon_lair.db"
        if not os.path.exists(db_path):
            print(f"Error: La base de datos no se encontró en {db_path}")
            exit()
        conn = sqlite3.connect(db_path)
        # Asumiendo que la tabla se llama 'bitcoin_prices' y tiene las columnas adecuadas.
        # Ajusta el nombre de la tabla si es diferente.
        query = "SELECT datetime, open, high, low, close, volume FROM bitcoin_prices"
        data = pd.read_sql(query, conn, index_col='datetime', parse_dates=['datetime'])
        conn.close()
        # Renombrar columnas para backtesting.py
        data.rename(columns={
            'open': 'Open',
            'high': 'High',
            'low': 'Low',
            'close': 'Close',
            'volume': 'Volume'
        }, inplace=True)
    else:
        raise ValueError("Fuente de datos no válida. Elija 'csv' o 'db'.")

    return data

# --- Funciones de Indicadores Personalizadas ---
# backtesting.py pasa un array de numpy a estas funciones.
# pandas-ta espera una Serie de pandas. Hacemos la conversión aquí.

def sma(data: pd.Series, length: int) -> pd.Series:
    """Wrapper para el indicador SMA de pandas-ta."""
    return ta.sma(pd.Series(data), length=length)

def rsi(data: pd.Series, length: int) -> pd.Series:
    """Wrapper para el indicador RSI de pandas-ta."""
    return ta.rsi(pd.Series(data), length=length)

def bbl(data: pd.Series, length: int) -> pd.Series:
    """Retorna la banda inferior de Bollinger."""
    bbands = ta.bbands(close=pd.Series(data), length=length)
    if bbands is not None and not bbands.empty:
        return bbands[f'BBL_{length}_2.0']
    return pd.Series(index=pd.Series(data).index, dtype=float)


def bbu(data: pd.Series, length: int) -> pd.Series:
    """Retorna la banda superior de Bollinger."""
    bbands = ta.bbands(close=pd.Series(data), length=length)
    if bbands is not None and not bbands.empty:
        return bbands[f'BBU_{length}_2.0']
    return pd.Series(index=pd.Series(data).index, dtype=float)


# Definir la clase de la estrategia
class TiburonStrategy(Strategy):
    # --- Parámetros de la Estrategia (con valores por defecto) ---
    rsi_len = 14
    sma_len = 50
    bband_len = 20
    confluence_n_signals = 2  # Número de señales para confluencia
    weights = {'technical': 1.0}
    confluence_threshold = 0.7

    def init(self):
        """
        Inicializa la estrategia. Se llama una vez al principio.
        """
        self.engine = AnalysisEngine(
            weights=self.weights,
            confluence_threshold=self.confluence_threshold
        )
        # Usar los wrappers para todos los indicadores
        self.sma = self.I(sma, self.data.Close, self.sma_len)
        self.rsi = self.I(rsi, self.data.Close, self.rsi_len)
        self.bbl = self.I(bbl, self.data.Close, self.bband_len)
        self.bbu = self.I(bbu, self.data.Close, self.bband_len)

    def next(self):
        """
        Define la lógica de la estrategia para cada paso de tiempo (vela).
        """
        latest_close = self.data.Close[-1]
        buy_signals = 0
        sell_signals = 0

        if latest_close > self.sma[-1]:
            buy_signals += 1
        elif latest_close < self.sma[-1]:
            sell_signals += 1

        if self.rsi[-1] < 30:
            buy_signals += 1
        elif self.rsi[-1] > 70:
            sell_signals += 1

        if latest_close <= self.bbl[-1]:
            buy_signals += 1
        elif latest_close >= self.bbu[-1]:
            sell_signals += 1

        technical_signal = 0
        if buy_signals >= self.confluence_n_signals:
            technical_signal = 1
        elif sell_signals >= self.confluence_n_signals:
            technical_signal = -1

        final_decision = self.engine.analyze({'technical': technical_signal})

        if final_decision == 'LONG' and not self.position:
            self.buy()
        elif final_decision == 'SHORT' and not self.position:
            self.sell()
        elif final_decision == 'NEUTRAL' and self.position:
            self.position.close()

def run_backtest_instance(data, strategy_class, params):
    """
    Instancia y ejecuta un backtest para una estrategia y parámetros dados.
    """
    # Crea una subclase de la estrategia con los parámetros sobreescritos
    class DynamicStrategy(strategy_class):
        pass

    for key, value in params.items():
        setattr(DynamicStrategy, key, value)

    if not data.empty and all(col in data.columns for col in ['Open', 'High', 'Low', 'Close', 'Volume']):
        bt = FractionalBacktest(data, DynamicStrategy, cash=10000, commission=.002)
        stats = bt.run()
        return stats
    else:
        print("El DataFrame está vacío o le faltan las columnas requeridas.")
        return None

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ejecuta un backtest para la TiburonStrategy.")
    parser.add_argument('--source', type=str, default='csv', choices=['csv', 'db'],
                        help="La fuente de los datos para el backtest ('csv' o 'db').")
    args = parser.parse_args()

    # Cargar datos
    data = load_data(args.source)

    # Parámetros por defecto para la ejecución directa
    default_params = {
        'rsi_len': 14,
        'sma_len': 50,
        'bband_len': 20,
        'confluence_n_signals': 2
    }

    # Ejecutar el backtest
    stats = run_backtest_instance(data, TiburonStrategy, default_params)

    if stats:
        print(stats)
        # La función plot no está disponible en el objeto de estadísticas directamente,
        # así que la lógica de ploteo se queda aquí si se necesita.
        # Para hacerlo, necesitaríamos que run_backtest_instance devuelva el objeto 'bt'.
        # Por ahora, solo imprimimos las estadísticas.
