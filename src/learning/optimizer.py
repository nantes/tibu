import pandas as pd
from src.config.manager import ConfigManager
from src.trade_recorder.recorder import DEFAULT_LOG_FILE_PATH

# Define constants for the learning algorithm
MIN_TRADES_FOR_ADJUSTMENT = 5
WIN_RATE_UPPER_THRESHOLD = 55.0  # %
WIN_RATE_LOWER_THRESHOLD = 45.0  # %
MAX_WEIGHT = 2.0
MIN_WEIGHT = 0.5
ANALYTICAL_LAYERS = ['technical', 'sentiment', 'derivatives', 'onchain', 'volatility']

def calculate_layer_win_rates(df: pd.DataFrame) -> dict:
    """
    Calculates the win rate for each analytical layer based on trade outcomes.
    A layer gets credit for a 'WIN' if its signal matched the trade direction.
    """
    win_rates = {layer: {'wins': 0, 'trades': 0, 'win_rate': 0.0} for layer in ANALYTICAL_LAYERS}

    for _, row in df.iterrows():
        outcome = row['outcome']
        decision = row['decision'] # 'LONG' or 'SHORT'

        for layer in ANALYTICAL_LAYERS:
            signal = row[layer] # Signal from that layer, e.g., 'LONG', 'SHORT', 'NEUTRAL'

            # A layer participates in a decision if its signal was not NEUTRAL
            if signal == decision:
                win_rates[layer]['trades'] += 1
                if outcome == 'WIN':
                    win_rates[layer]['wins'] += 1

    # Calculate final win rate percentage
    for layer in ANALYTICAL_LAYERS:
        if win_rates[layer]['trades'] > 0:
            win_rates[layer]['win_rate'] = (win_rates[layer]['wins'] / win_rates[layer]['trades']) * 100

    return win_rates

def adjust_weights():
    """
    Adjusts weights for each market regime independently based on performance in that regime.
    """
    print("\n--- ADAPTIVE LEARNING CYCLE INITIATED ---")

    config_manager = ConfigManager()
    learning_rate = config_manager.get_learning_rate()

    try:
        trade_log_df = pd.read_csv(DEFAULT_LOG_FILE_PATH)
    except FileNotFoundError:
        print("Trade log not found. Skipping weight adjustment.")
        print("--- ADAPTIVE LEARNING CYCLE COMPLETE ---")
        return

    # Filter out pending trades
    completed_trades_df = trade_log_df[trade_log_df['outcome'] != 'PENDING']

    if len(completed_trades_df) < MIN_TRADES_FOR_ADJUSTMENT:
        print("Not enough completed trades to adjust weights.")
        print("--- ADAPTIVE LEARNING CYCLE COMPLETE ---")
        return

    # Check if the required column exists before proceeding
    if 'market_regime' not in completed_trades_df.columns:
        print("Warning: 'market_regime' column not found in trade log. Skipping regime-based weight adjustment.")
        print("--- ADAPTIVE LEARNING CYCLE COMPLETE ---")
        return

    unique_regimes = completed_trades_df['market_regime'].unique()
    print(f"Found unique market regimes in trade log: {unique_regimes}")

    for regime in unique_regimes:
        print(f"\n--- Optimizing for Market Regime: {regime} ---")

        regime_trades_df = completed_trades_df[completed_trades_df['market_regime'] == regime]

        if len(regime_trades_df) < MIN_TRADES_FOR_ADJUSTMENT:
            print(f"Not enough trades ({len(regime_trades_df)}) for regime '{regime}'. Skipping.")
            continue

        # Calculate win rates for each layer within this regime
        layer_win_rates = calculate_layer_win_rates(regime_trades_df)

        # Get current weights for this regime
        current_weights = config_manager.get_weights(regime=regime)
        new_weights = current_weights.copy()
        initial_total_weight = sum(current_weights.values())

        adjustments_made = False
        for layer, stats in layer_win_rates.items():
            if layer not in new_weights: continue

            if stats['trades'] >= MIN_TRADES_FOR_ADJUSTMENT:
                current_weight = new_weights[layer]

                if stats['win_rate'] > WIN_RATE_UPPER_THRESHOLD:
                    new_weight = current_weight * (1 + learning_rate)
                    new_weights[layer] = new_weight
                    print(f"Layer '{layer}' is performing well in {regime}. Proposing weight increase.")
                    adjustments_made = True
                elif stats['win_rate'] < WIN_RATE_LOWER_THRESHOLD:
                    new_weight = current_weight * (1 - learning_rate)
                    new_weights[layer] = new_weight
                    print(f"Layer '{layer}' is underperforming in {regime}. Proposing weight decrease.")
                    adjustments_made = True

        if adjustments_made:
            # Normalize weights to maintain the same total weight sum
            current_total_weight = sum(new_weights.values())
            if current_total_weight > 0:
                for layer in new_weights:
                    adjusted_weight = (new_weights[layer] / current_total_weight) * initial_total_weight
                    # Cap weights to prevent extreme values
                    capped_weight = max(MIN_WEIGHT, min(MAX_WEIGHT, adjusted_weight))
                    new_weights[layer] = round(capped_weight, 3)

            config_manager.save_weights(regime, new_weights)
            print(f"New weights for regime '{regime}' have been calculated and saved: {new_weights}")
        else:
            print(f"No weight adjustments were necessary for regime '{regime}'.")

    print("\n--- ADAPTIVE LEARNING CYCLE COMPLETE ---")
