import pandas as pd
import logging
import sqlite3
from src.config.manager import ConfigManager
from src.database.manager import DB_FILE
from src.learning.genetic import GeneticOptimizer

logger = logging.getLogger(__name__)

# Define constants for the learning algorithm
MIN_TRADES_FOR_ADJUSTMENT = 5
ANALYTICAL_LAYERS = ['technical', 'sentiment', 'derivatives', 'onchain', 'volatility', 'echo', 'microstructure', 'ecosystem', 'vision', 'llm']

def adjust_weights():
    """
    Adjusts weights for each market regime independently based on performance in that regime.
    Uses a Genetic Algorithm to evolve the weight set towards higher profitability.
    """
    logger.debug(f"Executing {__name__}.adjust_weights...")
    logger.info("\n--- ADAPTIVE LEARNING CYCLE INITIATED (GENETIC EVOLUTION) ---")

    config_manager = ConfigManager()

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
        logger.info(f"Not enough completed trades ({len(completed_trades_df)}) to evolve weights.")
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
        logger.info(f"\n--- Evolving Weights for Market Regime: {regime} ---")

        regime_trades_df = completed_trades_df[completed_trades_df['market_regime'] == regime]

        if len(regime_trades_df) < MIN_TRADES_FOR_ADJUSTMENT:
            logger.info(f"Not enough trades ({len(regime_trades_df)}) for regime '{regime}'. Skipping evolution.")
            continue

        # Get current weights for this regime to seed the population
        current_weights = config_manager.get_weights_for_regime(regime=regime)

        # Instantiate Genetic Optimizer
        # Parameters can be tuned here or moved to config
        optimizer = GeneticOptimizer(
            population_size=30,
            generations=50,
            mutation_rate=0.4,
            crossover_rate=0.5,
            mutation_range=1.0
        )

        # Run optimization
        try:
            new_weights = optimizer.optimize(regime_trades_df, current_weights)

            # Save new weights
            if new_weights != current_weights:
                config_manager.save_weights(regime, new_weights)
                logger.info(f"🧬 GENETIC EVOLUTION SUCCESS: New weights for '{regime}' saved: {new_weights}")
            else:
                logger.info(f"GENETIC EVOLUTION: The current weight set remains the fittest for '{regime}'.")

        except Exception as e:
            logger.error(f"Error during genetic optimization for regime '{regime}': {e}", exc_info=True)

    logger.info("\n--- ADAPTIVE LEARNING CYCLE COMPLETE ---")
    logger.debug(f"{__name__}.adjust_weights completed.")
