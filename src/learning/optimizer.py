import pandas as pd
import logging
import sqlite3
from src.config.manager import ConfigManager
from src.database.manager import DB_FILE

logger = logging.getLogger(__name__)

# Define constants for the learning algorithm
MIN_TRADES_FOR_ADJUSTMENT = 5
WIN_RATE_UPPER_THRESHOLD = 55.0  # %
WIN_RATE_LOWER_THRESHOLD = 45.0  # %
WIN_RATE_CRITICAL_THRESHOLD = 35.0 # %
MAX_WEIGHT = 3.0
MIN_WEIGHT = 0.1
ANALYTICAL_LAYERS = ['technical', 'sentiment', 'derivatives', 'onchain', 'volatility', 'echo', 'microstructure', 'ecosystem', 'vision', 'llm']

def calculate_layer_win_rates(df: pd.DataFrame) -> dict:
    """
    Calculates the win rate for each analytical layer based on trade outcomes.
    A layer gets credit for a 'WIN' if its signal matched the trade direction.
    """
    logger.debug(f"Executing {__name__}.calculate_layer_win_rates...")
    win_rates = {layer: {'wins': 0, 'trades': 0, 'win_rate': 0.0} for layer in ANALYTICAL_LAYERS}

    for _, row in df.iterrows():
        outcome = row['outcome']
        decision = row['decision'] # 'LONG' or 'SHORT'

        for layer in ANALYTICAL_LAYERS:
            signal_value = row[layer] # Signal from that layer, e.g., 1, -1, 0

            # Map numeric signal to decision string
            signal_as_decision = 'NEUTRAL'
            if signal_value == 1:
                signal_as_decision = 'LONG'
            elif signal_value == -1:
                signal_as_decision = 'SHORT'

            # A layer participates in a decision if its signal matched the trade's direction
            if signal_as_decision == decision:
                win_rates[layer]['trades'] += 1
                if outcome == 'WIN':
                    win_rates[layer]['wins'] += 1

    # Calculate final win rate percentage
    for layer in ANALYTICAL_LAYERS:
        if win_rates[layer]['trades'] > 0:
            win_rates[layer]['win_rate'] = (win_rates[layer]['wins'] / win_rates[layer]['trades']) * 100

    logger.debug(f"{__name__}.calculate_layer_win_rates completed. Win rates: {win_rates}")
    return win_rates

def adjust_weights():
    """
    Adjusts weights for each market regime independently based on performance in that regime.
    """
    logger.debug(f"Executing {__name__}.adjust_weights...")
    logger.info("\n--- ADAPTIVE LEARNING CYCLE INITIATED ---")

    config_manager = ConfigManager()
    learning_rate = config_manager.get_learning_rate()

    try:
        with sqlite3.connect(DB_FILE) as conn:
            trade_log_df = pd.read_sql_query("SELECT * FROM trade_log", conn)
    except (sqlite3.Error, FileNotFoundError):
        logger.warning("Trade log not found or DB error. Skipping weight adjustment.")
        logger.info("--- ADAPTIVE LEARNING CYCLE COMPLETE ---")
        logger.debug(f"{__name__}.adjust_weights completed early: DB error.")
        return

    # Filter out pending trades
    completed_trades_df = trade_log_df[trade_log_df['outcome'] != 'PENDING'].copy()

    if len(completed_trades_df) < MIN_TRADES_FOR_ADJUSTMENT:
        logger.info("Not enough completed trades to adjust weights.")
        logger.info("--- ADAPTIVE LEARNING CYCLE COMPLETE ---")
        logger.debug(f"{__name__}.adjust_weights completed early: not enough trades.")
        return

    # Check if the required column exists before proceeding
    if 'market_regime' not in completed_trades_df.columns:
        logger.warning("'market_regime' column not found in trade log. Skipping regime-based weight adjustment.")
        logger.info("--- ADAPTIVE LEARNING CYCLE COMPLETE ---")
        logger.debug(f"{__name__}.adjust_weights completed early: no market_regime column.")
        return

    unique_regimes = completed_trades_df['market_regime'].unique()
    logger.info(f"Found unique market regimes in trade log: {unique_regimes}")

    for regime in unique_regimes:
        logger.info(f"\n--- Optimizing for Market Regime: {regime} ---")

        regime_trades_df = completed_trades_df[completed_trades_df['market_regime'] == regime]

        if len(regime_trades_df) < MIN_TRADES_FOR_ADJUSTMENT:
            logger.info(f"Not enough trades ({len(regime_trades_df)}) for regime '{regime}'. Skipping.")
            continue

        # Calculate win rates for each layer within this regime
        layer_win_rates = calculate_layer_win_rates(regime_trades_df)

        # Get current weights for this regime
        current_weights = config_manager.get_weights_for_regime(regime=regime)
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
                    logger.info(f"Layer '{layer}' is performing well in {regime} ({stats['win_rate']:.1f}%). Proposing weight increase.")
                    adjustments_made = True
                elif stats['win_rate'] < WIN_RATE_CRITICAL_THRESHOLD:
                    new_weight = current_weight * (1 - (learning_rate * 2)) # Aggressive reduction
                    new_weights[layer] = new_weight
                    logger.warning(f"Layer '{layer}' is CRITICALLY underperforming in {regime} ({stats['win_rate']:.1f}%). Slashing weight.")
                    adjustments_made = True
                elif stats['win_rate'] < WIN_RATE_LOWER_THRESHOLD:
                    new_weight = current_weight * (1 - learning_rate)
                    new_weights[layer] = new_weight
                    logger.info(f"Layer '{layer}' is underperforming in {regime} ({stats['win_rate']:.1f}%). Proposing weight decrease.")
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
            logger.info(f"New weights for regime '{regime}' have been calculated and saved: {new_weights}")
        else:
            logger.info(f"No weight adjustments were necessary for regime '{regime}'.")

    logger.info("\n--- ADAPTIVE LEARNING CYCLE COMPLETE ---")
    logger.debug(f"{__name__}.adjust_weights completed.")
