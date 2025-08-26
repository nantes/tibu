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
    It now tunes technical parameters, echo parameters, and weights.
    """
    # 1. Define the search space for all parameters

    # Technical indicator parameters
    tech_params = {
        'rsi_len': trial.suggest_int('rsi_len', 5, 30),
        'sma_len': trial.suggest_int('sma_len', 10, 100),
        'bband_len': trial.suggest_int('bband_len', 10, 50),
        'confluence_n_signals': trial.suggest_int('confluence_n_signals', 1, 3)
    }

    # Echo sense parameters
    echo_params = {
        'echo_similarity_threshold': trial.suggest_float('echo_similarity_threshold', 0.6, 0.99),
        'confluence_threshold': 0.35 # Keep this fixed for now to encourage trading
    }

    # Weight parameters
    # For this optimization, we focus on the interplay between technical and echo signals
    weights = {
        'technical': trial.suggest_float('weight_technical', 0.5, 2.0),
        'echo': trial.suggest_float('weight_echo', 0.2, 2.0),
        'sentiment': 0, # Ignored in this backtest
        'derivatives': 0, # Ignored in this backtest
        'onchain': 0, # Ignored in this backtest
        'volatility': 1.0 # Fixed
    }

    # 2. Combine all parameters for the backtest run
    all_params = {**tech_params, **echo_params, 'weights': weights}

    # --- Safeguard ---
    required_data_len = max(all_params['sma_len'], all_params['bband_len'])
    if len(regime_data) < required_data_len:
        return -1.0 # Penalize invalid configurations

    # 3. Run the backtest
    # We use TiburonEchoStrategy which understands all these new parameters
    bt = Backtest(regime_data, TiburonEchoStrategy, cash=100000, commission=.002)
    stats = bt.run(**all_params)

    # 4. Return the metric to maximize
    if stats and stats['Sharpe Ratio'] is not None and stats['# Trades'] > 5:
        return stats['Sharpe Ratio']

    # Return a very low number if Sharpe is bad or not enough trades happened
    return -1.0


def main():
    """
    Configures and launches an Optuna optimization study.
    This version focuses on calibrating the Echo sense.
    """
    print(f"\n--- Initiating optimization for Echo Sense ---")

    # For this focused optimization, we can run on the whole dataset
    # or select a specific regime. Let's use the whole dataset for broad applicability.
    study = optuna.create_study(direction='maximize')

    # Use a lambda to pass the data to the objective function
    study.optimize(lambda trial: objective(trial, data), n_trials=200) # Increased trials for better search

    best_params = study.best_trial.params

    print(f"\n--- OPTIMIZATION COMPLETE ---")
    print(f"Best Sharpe Ratio: {study.best_trial.value:.4f}")
    print(f"Discovered best parameters: {best_params}")

    # For now, we just print the results. The directive did not specify to save them automatically.
    # The next step would be to take these parameters and update config.json.
    print("\nOptimization finished. The parameters above can be used to update config.json.")


if __name__ == "__main__":
    main()
