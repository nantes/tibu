import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.backtesting.engine import BacktestEngine

def run():
    # Define paths relative to the repository root
    data_path = "shark_tank/data/bitcoin_master_backtest.csv"

    # Initialize Engine
    # We use a distinct DB file for backtesting to keep it clean
    engine = BacktestEngine(data_path=data_path, db_path="data/backtest_lair.db")

    print("🦈 TIBURÓN-01: Initiating Backtest Protocol...")

    # Run Simulation
    # learning_enabled=True mimics the original behavior of adjusting weights during the run
    results = engine.run(learning_enabled=True)

    if results:
        print(f"\n{'MÉTRICA':<25} | {'VALOR':<20}")
        print(f"{'-'*25}-+-{'-'*20}")
        print(f"{'Retorno Total':<25} | {results['total_return']:.2f}%")
        print(f"{'Máximo Drawdown':<25} | {results['max_drawdown']:.2f}%")
        print(f"{'Win Rate':<25} | {results['win_rate']:.2f}%")
        print(f"{'Número de Trades':<25} | {results['num_trades']}")
        print(f"{'Balance Final':<25} | {results['final_balance']:.2f} USDT")
        print(f"{'-'*25}-+-{'-'*20}\n")
    else:
        print("❌ Backtest failed (Data not found or other error).")

if __name__ == "__main__":
    run()
