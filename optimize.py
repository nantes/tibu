import optuna
import sys
import os
import json
import pandas as pd
import numpy as np

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

# Use the new, more advanced backtesting strategy and its data loader
from shark_tank.run_backtest import load_data, setup_test_database, PrimingStrategy, TiburonEchoStrategy
from backtesting import Backtest

# Global setup to ensure a consistent historical context for all optimization trials
print("--- Preparing historical context for optimization ---")
setup_test_database()
data = load_data()
print("Running priming strategy once to create a shared trade history...")
bt_prime = Backtest(data, PrimingStrategy, cash=100000, commission=.002)
bt_prime.run()
print("--- Historical context ready ---")


def objective(trial, regime_data: pd.DataFrame):
    """
    Objective function that Optuna will try to maximize.
    It now tunes parameters for technicals, Echo, and Blood Instinct.
    """
    # 1. Define the search space for all parameters

    # Technical indicator parameters (can be fixed or tuned)
    tech_params = {
        'rsi_len': 14, # Fixed for this study
        'sma_len': 50, # Fixed for this study
        'bband_len': 20, # Fixed for this study
        'confluence_n_signals': 2 # Fixed for this study
    }

    # Instinto de Sangre (Sentiment Frenzy) parameters
    frenzy_params = {
        'sentiment_frenzy_threshold': trial.suggest_float('sentiment_frenzy_threshold', 1.5, 3.5),
        'sentiment_frenzy_multiplier': trial.suggest_float('sentiment_frenzy_multiplier', 1.5, 4.0)
    }

    # Eco del Depredador parameters
    echo_params = {
        'echo_similarity_threshold': trial.suggest_float('echo_similarity_threshold', 0.7, 0.99),
        'confluence_threshold': 0.35 # Keep fixed to encourage trading
    }

    # Weight parameters, focusing on the new instincts
    weights = {
        'technical': 1.0, # Fixed as a baseline
        'echo': trial.suggest_float('weight_echo', 0.2, 2.0),
        'sentiment': trial.suggest_float('weight_sentiment', 0.2, 2.0),
        'derivatives': 0,
        'onchain': 0,
        'volatility': 1.0
    }

    # 2. Combine all parameters for the backtest run
    all_params = {**tech_params, **frenzy_params, **echo_params, 'weights': weights}

    # --- Safeguard ---
    required_data_len = max(all_params['sma_len'], all_params['bband_len'])
    if len(regime_data) < required_data_len:
        return -1.0

    # 3. Run the backtest
    bt = Backtest(regime_data, TiburonEchoStrategy, cash=100000, commission=.002)
    stats = bt.run(**all_params)

    # 4. Return the metric to maximize
    # We prioritize Sharpe Ratio, but only if the bot is active
    if stats is not None and stats['# Trades'] > 5:
        # Return Sharpe Ratio, or a very low number if it's NaN
        return stats['Sharpe Ratio'] if pd.notna(stats['Sharpe Ratio']) else -1.0

    return -1.0


def main():
    """
    Configures and launches an Optuna optimization study to calibrate new instincts.
    """
    print(f"\n--- INICIANDO SUEÑO DEL DEPREDADOR: CALIBRACIÓN DE INSTINTOS ---")

    study = optuna.create_study(direction='maximize')

    # Run the study on the entire dataset to find a globally effective calibration
    # n_trials reduced to fit within execution time limits of the environment.
    study.optimize(lambda trial: objective(trial, data), n_trials=50)

    best_params = study.best_trial.params

    print(f"\n--- OPTIMIZACIÓN COMPLETA ---")
    print(f"Mejor Sharpe Ratio Descubierto: {study.best_trial.value:.4f}")
    print(f"Parámetros de Mayor Letalidad: {best_params}")

    # The directive is to report the parameters. Saving them is a future step.
    print("\nEl 'sueño' ha terminado. Los instintos han sido afilados.")
    print("La siguiente directiva puede ser actualizar 'config.json' con estos parámetros.")


if __name__ == "__main__":
    main()
