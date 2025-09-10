import pandas as pd
from backtesting import Strategy
from backtesting import Backtest
import pandas_ta as ta
import sys
import os
import sqlite3
import numpy as np

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.analysis import AnalysisEngine
from src.config.manager import ConfigManager
from src.strategies.confluence import ConfluenceStrategy
from src.trade_recorder.recorder import record_trade, update_trade_outcome
from src.database.manager import initialize_database
from src.signals.echo import EchoAnalyzer

# --- Database Setup ---
BACKTEST_DB = 'data/shark_tank_lair.db'

def setup_test_database():
    """Initializes a clean database for the backtest."""
    if os.path.exists(BACKTEST_DB):
        os.remove(BACKTEST_DB)

    import src.database.manager
    # We must pass the path explicitly, as the default argument in the function
    # signature will not be updated by changing the global variable.
    initialize_database(db_path=BACKTEST_DB)

# --- Data Loading ---
def load_data():
    """Loads data from the CSV file."""
    data_path = "shark_tank/data/bitcoin_2y.csv"
    try:
        data = pd.read_csv(data_path, index_col=0, parse_dates=True)
    except FileNotFoundError:
        print(f"Error: Data file not found at {data_path}")
        exit()
    data.rename(columns={
        'openPriceUsd': 'Open', 'highPriceUsd': 'High',
        'lowPriceUsd': 'Low', 'closePriceUsd': 'Close', 'volume': 'Volume'
    }, inplace=True)
    return data

# --- Base Strategy with Signal Generation ---
class BaseStrategy(Strategy):
    rsi_len = 14
    sma_len = 50
    bband_len = 20
    confluence_n_signals = 2

    def get_technical_signal(self):
        buy_signals = 0
        sell_signals = 0
        latest_close = self.data.Close[-1]
        if latest_close > self.sma[-1]: buy_signals += 1
        elif latest_close < self.sma[-1]: sell_signals += 1
        if self.rsi[-1] < 30: buy_signals += 1
        elif self.rsi[-1] > 70: sell_signals += 1
        if latest_close <= self.bbl[-1]: buy_signals += 1
        elif latest_close >= self.bbu[-1]: sell_signals += 1
        if buy_signals >= self.confluence_n_signals: return 1
        if sell_signals >= self.confluence_n_signals: return -1
        return 0

    def init(self):
        self.sma = self.I(ta.sma, pd.Series(self.data.Close), self.sma_len)
        self.rsi = self.I(ta.rsi, pd.Series(self.data.Close), self.rsi_len)
        indicator_tuple = self.I(ta.bbands, pd.Series(self.data.Close), length=self.bband_len)
        self.bbl = indicator_tuple[0]
        self.bbu = indicator_tuple[2]

# --- Priming Strategy to Populate Database ---
class PrimingStrategy(BaseStrategy):
    def next(self):
        technical_signal = self.get_technical_signal()

        if technical_signal == 1 and not self.position:
            self.buy()
            # Mock signals for priming, ensuring volatility is 1 like in the main strategy
            signals = {'technical': technical_signal, 'sentiment': 0, 'derivatives': 0, 'onchain': 0, 'volatility': 1, 'microstructure': 0, 'fear_greed': 0}
            record_trade('LONG', 'PENDING', self.data.Close[-1], 1, signals, 'Uptrend', db_file=BACKTEST_DB)

        elif technical_signal == -1 and not self.position:
            self.sell()
            signals = {'technical': technical_signal, 'sentiment': 0, 'derivatives': 0, 'onchain': 0, 'volatility': 1, 'microstructure': 0, 'fear_greed': 0}
            record_trade('SHORT', 'PENDING', self.data.Close[-1], 1, signals, 'Downtrend', db_file=BACKTEST_DB)

        if self.position:
            with sqlite3.connect(BACKTEST_DB) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT trade_id FROM trade_log WHERE outcome = 'PENDING' ORDER BY timestamp DESC LIMIT 1")
                trade_to_close = cursor.fetchone()

            if trade_to_close:
                trade_id = trade_to_close[0]
                pnl = self.position.pl_pct
                if abs(pnl) > 0.02 or (technical_signal == -1 and self.position.is_long) or (technical_signal == 1 and self.position.is_short):
                    outcome = 'WIN' if pnl > 0 else 'LOSS'
                    self.position.close()
                    update_trade_outcome(trade_id, outcome, db_file=BACKTEST_DB)

# --- Main Strategy with Echo Sense ---
# This strategy now acts as a harness for the real AnalysisEngine and ConfluenceStrategy
class TiburonBacktestStrategy(BaseStrategy):
    # Parameters that will be passed from the Backtest.run() call
    weights = {}
    confluence_threshold = 0.1  # Default to the aggressive value for our test
    echo_similarity_threshold = 0.8
    fng_aggression_factor = 0.1

    def init(self):
        super().init()

        # 1. Create an instance of the real EchoAnalyzer
        echo_analyzer = EchoAnalyzer(
            similarity_threshold=self.echo_similarity_threshold,
            db_file=BACKTEST_DB
        )

        # 2. Create an instance of the real ConfluenceStrategy, injecting dependencies
        confluence_strategy = ConfluenceStrategy(
            weights=self.weights,
            confluence_threshold=self.confluence_threshold,
            echo_analyzer=echo_analyzer,
            ecosystem_analyzer=None,  # Not used in backtest
            fng_aggression_factor=self.fng_aggression_factor
        )

        # 3. Create the AnalysisEngine, injecting the configured strategy
        self.engine = AnalysisEngine(strategy=confluence_strategy)

    def next(self):
        # In a real scenario, data would be fetched live. Here, we mock it.
        technical_signal = self.get_technical_signal()
        market_data = {
            'technical': technical_signal,
            'sentiment': {'signal': 0, 'frenzy_mode_active': False}, # Mocked
            'derivatives': 0, # Mocked
            'onchain': 0, # Mocked
            'volatility': 1, # Mocked (1 means "pass filter")
            'microstructure': 0, # Mocked
            'fear_greed': 0, # Mocked
            'echo': 0 # Placeholder, will be calculated by the engine
        }

        # The engine delegates the decision to the injected ConfluenceStrategy
        final_decision = self.engine.analyze(market_data)

        if final_decision == 'LONG' and not self.position:
            self.buy()
        elif final_decision == 'SHORT' and not self.position:
            self.sell()

def run_and_print_stats(strategy, name, data, confluence_threshold, echo_weight_override=None):
    print(f"--- Running Backtest: {name} ---")

    config = ConfigManager()
    weights = config.get_weights_for_regime('Uptrend')
    if echo_weight_override is not None:
        weights['echo'] = echo_weight_override

    bt = Backtest(data, strategy, cash=100000, commission=.002)
    stats = bt.run(
        weights=weights,
        confluence_threshold=confluence_threshold
    )

    print(f"\n--- Results for {name} ---")
    print(stats)
    print("-----------------------------------\n")
    return stats

if __name__ == "__main__":
    setup_test_database()
    data = load_data()

    print("--- Running Priming Strategy to Generate Trade History ---")
    bt_prime = Backtest(data, PrimingStrategy, cash=100000, commission=.002)
    bt_prime.run()
    print("--- Priming Complete. Database has been populated. ---\n")

    # Run with the aggressive threshold to see if it trades
    print("\n\n--- RUNNING AGGRESSIVE STRATEGY (PHASE 57.1 TEST) ---")
    stats_alfa = run_and_print_stats(TiburonBacktestStrategy, "Alfa (Aggressive)", data, confluence_threshold=0.1, echo_weight_override=0.5)

    # Run with the original, conservative threshold as a control
    print("\n\n--- RUNNING CONSERVATIVE STRATEGY (CONTROL) ---")
    stats_control = run_and_print_stats(TiburonBacktestStrategy, "Control (Conservative)", data, confluence_threshold=0.7, echo_weight_override=0.5)

    print("--- LETHALITY REPORT: ECO SENSE ---")
    if stats_alfa is not None and stats_control is not None:
        print(f"{'Metric':<20} | {'Alfa (Echo On)':<20} | {'Control (Echo Off)':<20}")
        print(f"{'-'*20}-+-{'-'*20}-+-{'-'*20}")

        metrics_to_compare = ['Return [%]', 'Win Rate [%]', 'Sharpe Ratio', 'Max. Drawdown [%]', '# Trades']
        for metric in metrics_to_compare:
            alfa_val = stats_alfa.get(metric, 0.0)
            control_val = stats_control.get(metric, 0.0)
            print(f"{metric:<20} | {f'{alfa_val:.2f}':<20} | {f'{control_val:.2f}':<20}")
    else:
        print("Could not generate one or both simulation results.")
