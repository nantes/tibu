import optuna
import sys
import os

# Añadir el directorio raíz al sys.path para asegurar que encuentre el paquete shark_tank
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from shark_tank.run_backtest import load_data, run_backtest_instance, TiburonStrategy

# 1. Cargar los datos una sola vez para todo el estudio de optimización
# Nos aseguramos de que se lean desde la base de datos.
try:
    data = load_data(source='db')
except Exception as e:
    print(f"No se pudieron cargar los datos de la base de datos: {e}")
    print("Asegúrese de que el archivo 'tiburon_lair.db' existe y contiene la tabla 'bitcoin_prices'.")
    sys.exit(1)

def objective(trial):
    """
    Función objetivo que Optuna intentará maximizar.
    """
    # 2. Sugerir hiperparámetros para este ensayo
    params = {
        'rsi_len': trial.suggest_int('rsi_len', 5, 30),
        'sma_len': trial.suggest_int('sma_len', 10, 100),
        'bband_len': trial.suggest_int('bband_len', 10, 50),
        'confluence_n_signals': trial.suggest_int('confluence_n_signals', 1, 3)
    }

    # 3. Ejecutar el backtest con los parámetros sugeridos
    stats = run_backtest_instance(data, TiburonStrategy, params)

    # 4. Devolver la métrica a optimizar
    # Si el backtest falla o no produce estadísticas, devolvemos un valor bajo
    # para que Optuna descarte esta combinación de parámetros.
    if stats is not None and 'Sharpe Ratio' in stats:
        return stats['Sharpe Ratio']
    return 0.0

def main():
    """
    Configura y lanza el estudio de optimización de Optuna.
    """
    # Creamos un estudio. 'direction="maximize"' significa que queremos maximizar el valor de retorno de 'objective'.
    study = optuna.create_study(direction='maximize')

    # Iniciamos la optimización. 'n_trials' es el número de veces que se ejecutará el 'objective'.
    study.optimize(objective, n_trials=100)

    # Imprimimos los resultados del mejor ensayo
    print("\n--- Proceso de Optimización Completado ---")
    print("Mejor ensayo encontrado:")

    trial = study.best_trial

    print(f"  Valor (Sharpe Ratio): {trial.value:.4f}")
    print("  Parámetros:")
    for key, value in trial.params.items():
        print(f"    {key}: {value}")

if __name__ == "__main__":
    main()
