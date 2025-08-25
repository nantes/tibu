import optuna
import sys
import os
import json
import pandas as pd
import numpy as np

# Añadir el directorio raíz al sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from shark_tank.run_backtest import load_data, run_backtest_instance, TiburonStrategy
from src.data.context import MarketDataContext

def classify_regime_historically(price_df: pd.DataFrame, long_term_sma_period: int = 200, threshold_pct: float = 0.05) -> pd.DataFrame:
    """
    Clasifica cada punto de datos histórico en un régimen de mercado.
    """
    df = price_df.copy()
    sma_column_name = f'SMA_{long_term_sma_period}'

    if sma_column_name not in df.columns:
        raise ValueError(f"La columna '{sma_column_name}' no se encuentra en el DataFrame.")

    # Definir las bandas superior e inferior para cada punto de datos
    upper_band = df[sma_column_name] * (1 + threshold_pct)
    lower_band = df[sma_column_name] * (1 - threshold_pct)

    # Definir condiciones para cada régimen
    conditions = [
        df['Close'] > upper_band,
        df['Close'] < lower_band
    ]
    choices = ['Uptrend', 'Downtrend']

    # Usar numpy.select para asignar regímenes
    df['regime'] = np.select(conditions, choices, default='Sideways')

    return df

def objective(trial, data: pd.DataFrame):
    """
    Función objetivo que Optuna intentará maximizar.
    """
    params = {
        'rsi_len': trial.suggest_int('rsi_len', 5, 30),
        'sma_len': trial.suggest_int('sma_len', 10, 100),
        'bband_len': trial.suggest_int('bband_len', 10, 50),
        'confluence_n_signals': trial.suggest_int('confluence_n_signals', 1, 3)
    }

    # --- salvaguarda ---
    # Si la longitud de los datos es menor que la ventana del indicador, el backtest fallará.
    # Devolvemos un valor bajo para que Optuna descarte esta prueba.
    required_data_len = max(params['sma_len'], params['bband_len'])
    if len(data) < required_data_len:
        return -1.0 # Penalización por configuración inválida

    stats = run_backtest_instance(data, TiburonStrategy, params)

    if stats is not None and 'Sharpe Ratio' in stats and stats['Sharpe Ratio'] is not None:
        return stats['Sharpe Ratio']
    return 0.0

def main():
    """
    Configura y lanza estudios de optimización de Optuna para cada régimen de mercado.
    """
    print("Cargando datos históricos...")
    try:
        data = load_data(source='db')
    except Exception as e:
        print(f"No se pudieron cargar los datos de la base de datos: {e}")
        print("Asegúrese de que el archivo 'tiburon_lair.db' existe y contiene la tabla 'bitcoin_prices'.")
        sys.exit(1)

    print("Precalculando indicadores y regímenes de mercado...")
    # Usar MarketDataContext para calcular indicadores como SMA_200
    market_context = MarketDataContext(data)
    # Clasificar cada punto de datos histórico en un régimen
    data_with_regimes = classify_regime_historically(market_context.price_df)

    regimes = ["Uptrend", "Downtrend", "Sideways"]
    optimized_parameters = {}

    for regime in regimes:
        print(f"\n--- Iniciando optimización para el régimen: {regime} ---")

        # Filtrar datos para el régimen actual
        regime_data = data_with_regimes[data_with_regimes['regime'] == regime].copy()

        if regime_data.empty:
            print(f"No hay datos disponibles para el régimen {regime}. Saltando...")
            continue

        # Crear un estudio para este régimen
        study = optuna.create_study(direction='maximize')

        # Usar una función lambda para pasar los datos filtrados al objetivo
        study.optimize(lambda trial: objective(trial, regime_data), n_trials=100) # n_trials reducido para velocidad

        best_params = study.best_trial.params
        optimized_parameters[regime] = best_params

        print(f"--- Optimización para {regime} completada ---")
        print(f"Mejor Sharpe Ratio: {study.best_trial.value:.4f}")
        print(f"Mejores Parámetros: {best_params}")

    print("\n--- Proceso de Optimización General Completado ---")
    print("Guardando los mejores parámetros en config.json...")

    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        config = {}

    config['optimized_parameters'] = optimized_parameters

    with open('config.json', 'w') as f:
        json.dump(config, f, indent=4)

    print("Parámetros optimizados guardados con éxito.")

if __name__ == "__main__":
    main()
