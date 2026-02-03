import sqlite3
import pandas as pd
import logging
import os
import time
from datetime import datetime, timedelta, timezone
from src.config.manager import ConfigManager
from src.learning.genetic import GeneticOptimizer
from src.backtesting.engine import BacktestEngine
from src.learning.parameter_optimizer import StrategyParameterOptimizer
from src.signals.llm_analysis import LLMAnalyzer
from src.database.manager import save_strategy_parameters
from src.notification.telegram_bot import TelegramBot

logger = logging.getLogger(__name__)

class MetaAgent:
    """
    The Meta-Agent acts as the "Manager of Managers".
    It analyzes the performance of different LLM providers/models in specific roles
    (Risk Analyst, Growth Analyst, Portfolio Manager) and dynamically reassigns them
    to optimize the collective intelligence of the system.
    """
    def __init__(self, config_manager: ConfigManager = None):
        self.config_manager = config_manager or ConfigManager()
        self.db_path = self.config_manager.get_database_path()
        self.llm_analyzer = LLMAnalyzer()

    def evaluate_performance(self, lookback_days: int = 30) -> pd.DataFrame:
        """
        Analyzes the database to calculate performance metrics for each (Role, Provider, Model) tuple.
        Returns a DataFrame with columns: [role, provider, model, total_trades, win_rate, profit_factor]
        """
        logger.info(f"Meta-Agent: Evaluating agent performance (Last {lookback_days} days)...")

        cutoff_date = (datetime.now(timezone.utc) - timedelta(days=lookback_days)).isoformat()

        query = """
        SELECT
            l.role,
            l.provider,
            l.model,
            t.outcome,
            t.entry_price,
            t.pnl_percent,
            t.timestamp
        FROM trade_log t
        JOIN llm_analysis_logs l ON t.session_id = l.session_id
        WHERE t.timestamp >= ?
          AND t.outcome IN ('WIN', 'LOSS')
        """

        try:
            with sqlite3.connect(self.db_path) as conn:
                # We fetch the raw data first
                df = pd.read_sql_query(query, conn, params=(cutoff_date,))

            if df.empty:
                logger.warning("Meta-Agent: No completed trades found with linked LLM sessions.")
                return pd.DataFrame()

            # Group by Role, Provider, Model
            results = []
            grouped = df.groupby(['role', 'provider', 'model'])

            for (role, provider, model), group in grouped:
                total_trades = len(group)
                wins = len(group[group['outcome'] == 'WIN'])
                losses = len(group[group['outcome'] == 'LOSS'])
                win_rate = (wins / total_trades) if total_trades > 0 else 0.0

                # --- Drawdown Calculation ---
                # Sort by timestamp to ensure correct sequence
                group_sorted = group.sort_values(by='timestamp')

                equity = 1.0
                peak = 1.0
                max_drawdown = 0.0

                for _, row in group_sorted.iterrows():
                    pnl = row['pnl_percent']

                    # Fallback for legacy data or missing PnL
                    if pd.isna(pnl):
                        if row['outcome'] == 'WIN':
                            pnl = 0.02 # Assume 2% win
                        else:
                            pnl = -0.01 # Assume 1% loss

                    equity *= (1 + pnl)

                    if equity > peak:
                        peak = equity

                    drawdown = (equity - peak) / peak
                    if drawdown < max_drawdown:
                        max_drawdown = drawdown

                # Score: Win Rate weighted by volume (robustness) and penalized by Drawdown (risk)
                # (1 + max_drawdown) is a factor <= 1 (since max_drawdown is negative)
                risk_factor = max(0.0, 1.0 + max_drawdown)  # Ensure non-negative
                volume_factor = (1 - 1 / (total_trades + 1))

                score = win_rate * volume_factor * risk_factor

                results.append({
                    "role": role,
                    "provider": provider,
                    "model": model,
                    "total_trades": total_trades,
                    "wins": wins,
                    "losses": losses,
                    "win_rate": win_rate,
                    "max_drawdown": max_drawdown,
                    "score": score
                })

            results_df = pd.DataFrame(results)
            logger.info(f"Meta-Agent: Performance evaluation complete. Analyzed {len(df)} trade-agent interactions.")
            return results_df.sort_values(by=["role", "score"], ascending=[True, False])

        except Exception as e:
            logger.error(f"Meta-Agent: Error evaluating performance: {e}", exc_info=True)
            return pd.DataFrame()

    def optimize_roles(self):
        """
        Compares current configuration with performance data and applies changes if significant improvements are found.
        """
        logger.info("Meta-Agent: Starting Role Optimization Protocol...")

        performance_df = self.evaluate_performance()
        if performance_df.empty:
            logger.info("Meta-Agent: Insufficient data to optimize roles.")
            return

        current_llm_config = self.config_manager.get_llm_config()
        current_roles = current_llm_config.get("agent_roles", {})

        # We need a fallback/default provider from main config if role not specified
        default_provider = current_llm_config.get("provider", "ollama")
        default_model = current_llm_config.get("model", "llama3")

        roles_to_optimize = ["risk_analyst", "growth_analyst", "portfolio_manager"]
        new_roles_config = current_roles.copy()
        changes_made = False

        min_trades_threshold = 5 # Minimum trades to consider a model valid for promotion
        score_improvement_threshold = 0.05 # 5% score improvement needed to switch

        for role in roles_to_optimize:
            role_df = performance_df[performance_df['role'] == role]
            if role_df.empty:
                continue

            # Identify the current model for this role
            current_role_config = current_roles.get(role, {"provider": default_provider, "model": default_model})
            current_provider = current_role_config.get("provider")
            current_model = current_role_config.get("model")

            # Get current model's stats
            current_stats = role_df[
                (role_df['provider'] == current_provider) &
                (role_df['model'] == current_model)
            ]

            current_score = current_stats.iloc[0]['score'] if not current_stats.empty else 0.0

            # Find best performing model for this role
            # Filter for minimum robustness
            valid_candidates = role_df[role_df['total_trades'] >= min_trades_threshold]

            if valid_candidates.empty:
                logger.debug(f"Meta-Agent: No candidates with enough trades (>={min_trades_threshold}) for {role}.")
                continue

            best_candidate = valid_candidates.iloc[0] # Already sorted by score desc
            best_score = best_candidate['score']

            logger.info(f"Meta-Agent Analysis for {role}: Current ({current_model}) Score: {current_score:.4f} | Best ({best_candidate['model']}) Score: {best_score:.4f}")

            if best_score > (current_score + score_improvement_threshold):
                if (best_candidate['model'] != current_model) or (best_candidate['provider'] != current_provider):
                    logger.info(f"🚀 Meta-Agent: PROMOTION! Switching {role} from {current_provider}/{current_model} to {best_candidate['provider']}/{best_candidate['model']} (Score +{best_score - current_score:.4f})")

                    new_roles_config[role] = {
                        "provider": best_candidate['provider'],
                        "model": best_candidate['model']
                    }
                    changes_made = True
            else:
                logger.debug(f"Meta-Agent: {role} is optimal or improvement not significant.")

        if changes_made:
            self.config_manager.save_llm_roles(new_roles_config)
            logger.info("Meta-Agent: Optimization complete. Config updated.")
        else:
            logger.info("Meta-Agent: No changes required. System is stable.")

    def optimize_strategy(self):
        """
        Adjusts weights for each market regime independently based on performance in that regime.
        Uses a Genetic Algorithm to evolve the weight set towards higher profitability.
        """
        logger.info("Meta-Agent: Starting Strategy Optimization Protocol (Genetic Evolution)...")

        # Constants
        MIN_TRADES_FOR_ADJUSTMENT = 5

        try:
            with sqlite3.connect(self.db_path) as conn:
                trade_log_df = pd.read_sql_query("SELECT * FROM trade_log", conn)
        except (sqlite3.Error, FileNotFoundError):
            logger.warning("Meta-Agent: Trade log not found or DB error. Skipping strategy optimization.")
            return

        # Filter out pending trades
        completed_trades_df = trade_log_df[trade_log_df['outcome'] != 'PENDING'].copy()

        if len(completed_trades_df) < MIN_TRADES_FOR_ADJUSTMENT:
            logger.info(f"Meta-Agent: Not enough completed trades ({len(completed_trades_df)}) to evolve weights.")
            return

        # Check if the required column exists before proceeding
        if 'market_regime' not in completed_trades_df.columns:
            logger.warning("Meta-Agent: 'market_regime' column not found in trade log. Skipping regime-based weight adjustment.")
            return

        unique_regimes = completed_trades_df['market_regime'].unique()
        logger.info(f"Meta-Agent: Found unique market regimes in trade log: {unique_regimes}")

        changes_made = False

        for regime in unique_regimes:
            if not regime:
                continue

            logger.info(f"Meta-Agent: Evolving Weights for Market Regime: {regime}")

            regime_trades_df = completed_trades_df[completed_trades_df['market_regime'] == regime]

            if len(regime_trades_df) < MIN_TRADES_FOR_ADJUSTMENT:
                logger.info(f"Meta-Agent: Not enough trades ({len(regime_trades_df)}) for regime '{regime}'. Skipping evolution.")
                continue

            # Get current weights for this regime to seed the population
            current_weights = self.config_manager.get_weights_for_regime(regime=regime)

            # Retrieve strategic parameters
            strategy_config = self.config_manager.get_strategy_config()
            confluence_threshold = strategy_config.get('params', {}).get('confluence_threshold', 0.7)
            fng_aggression_factor = self.config_manager.get_fng_aggression_factor()

            # Instantiate Genetic Optimizer
            optimizer = GeneticOptimizer(
                population_size=30,
                generations=50,
                mutation_rate=0.4,
                crossover_rate=0.5,
                mutation_range=1.0,
                confluence_threshold=confluence_threshold,
                fng_aggression_factor=fng_aggression_factor
            )

            # Run optimization
            try:
                new_weights = optimizer.optimize(regime_trades_df, current_weights)

                # Save new weights
                if new_weights != current_weights:
                    self.config_manager.save_weights(regime, new_weights)
                    logger.info(f"🧬 GENETIC EVOLUTION SUCCESS: New weights for '{regime}' saved.")
                    changes_made = True
                else:
                    logger.info(f"GENETIC EVOLUTION: The current weight set remains the fittest for '{regime}'.")

            except Exception as e:
                logger.error(f"Meta-Agent: Error during genetic optimization for regime '{regime}': {e}", exc_info=True)

        if changes_made:
            logger.info("Meta-Agent: Strategy Optimization complete. Config updated.")
        else:
            logger.info("Meta-Agent: Strategy Optimization complete. No changes required.")

    def should_optimize_parameters(self) -> bool:
        """
        Checks if it's time to run the strategy parameter optimization.
        Includes a safety cooldown on startup to prevent blocking first hunts.
        """
        last_run = self.config_manager.get_last_parameter_optimization_timestamp()
        interval_hours = self.config_manager.get_parameter_optimization_interval_hours()

        # Startup Cooldown: If never run, don't run immediately. 
        # Wait for at least 10 minutes of system life to prioritize hunting.
        if last_run == 0.0:
            # We initialize it with a 'soft start' by setting it to 
            # now - (interval + some_time) but here we just return False 
            # and let the next check (after interval) handle it.
            # OR better: save current time as 'fake last run' to delay it.
            logger.info("Meta-Agent: Initializing optimization schedule. Cooldown active for first 10 minutes.")
            self.config_manager.save_last_parameter_optimization_timestamp(time.time() - (interval_hours * 3600) + 600)
            return False

        elapsed_hours = (time.time() - last_run) / 3600
        return elapsed_hours >= interval_hours

    def optimize_strategy_parameters(self):
        """
        Periodically runs a genetic algorithm to optimize strategy parameters (e.g. RSI length)
        for each market regime using the BacktestEngine.
        """
        logger.info("Meta-Agent: Starting Strategy Parameter Optimization Protocol...")

        # Determine data path.
        data_path = "data/master_ocean.csv"

        # We rely on BacktestEngine's new freshness check to regenerate data if needed
        # Use in-memory DB for the temporary backtest environment to avoid locking main DB
        # Set data freshness to 24h (or match optimization interval)
        freshness = self.config_manager.get_parameter_optimization_interval_hours()
        backtest_engine = BacktestEngine(data_path=data_path, db_path=":memory:", data_freshness_hours=freshness)

        optimizer = StrategyParameterOptimizer(
            backtest_engine,
            population_size=10,
            generations=5,
            mutation_rate=0.2,
            crossover_rate=0.5,
            elite_size=2
        )

        regimes = ["Uptrend", "Downtrend", "Sideways"]
        drift_alerts = []
        DRIFT_THRESHOLD = 0.20 # 20% change triggers alert

        for regime in regimes:
            logger.info(f"Meta-Agent: Optimizing parameters for {regime}...")
            try:
                # Capture old parameters for drift detection
                old_params = self.config_manager.get_optimized_parameters(regime)

                # Get suggestions from LLM
                suggestions = self.llm_analyzer.get_strategy_suggestions(regime)

                best_params, best_fitness, metrics = optimizer.optimize(regime, suggestions=suggestions)

                # Save to config
                if best_params:
                    # Drift Detection Logic
                    if old_params:
                        for key, new_val in best_params.items():
                            if key in old_params and isinstance(new_val, (int, float)) and key != '_stability_score':
                                old_val = old_params[key]
                                if isinstance(old_val, (int, float)) and old_val != 0:
                                    change_pct = abs(new_val - old_val) / abs(old_val)
                                    if change_pct > DRIFT_THRESHOLD:
                                        msg = f"{regime}: {key} changed from {old_val} to {new_val} ({change_pct:.1%})"
                                        drift_alerts.append(msg)
                                        logger.warning(f"Meta-Agent: Parameter Drift Detected! {msg}")

                    # Inject stability score into params for observability
                    best_params['_stability_score'] = round(best_fitness, 4)

                    # Inject final mutation rate for observability
                    if 'final_mutation_rate' in metrics:
                         best_params['_final_mutation_rate'] = round(metrics['final_mutation_rate'], 4)

                    self.config_manager.save_optimized_parameters(regime, best_params)

                    # Save history to DB
                    try:
                        save_strategy_parameters(regime, best_params, best_fitness, self.db_path)
                    except Exception as e:
                        logger.error(f"Meta-Agent: Failed to save parameter history to DB: {e}")

                    logger.info(f"Meta-Agent: Saved optimized parameters for {regime}: {best_params} (Score: {best_fitness:.4f})")
            except Exception as e:
                logger.error(f"Meta-Agent: Error optimizing parameters for {regime}: {e}", exc_info=True)

        # Handle Drift Alerts
        if drift_alerts:
            alert_msg = "⚠️ *PARAMETER DRIFT DETECTED*\n" + "\n".join(drift_alerts)

            telegram_config = self.config_manager.get_telegram_config()
            if telegram_config.get("enabled"):
                try:
                    bot = TelegramBot(telegram_config["bot_token"], telegram_config["chat_id"])
                    bot.send_message(alert_msg)
                    logger.info("Meta-Agent: Sent drift alert via Telegram.")
                except Exception as e:
                    logger.error(f"Meta-Agent: Failed to send Telegram alert: {e}")

        # Update timestamp
        self.config_manager.save_last_parameter_optimization_timestamp(time.time())

if __name__ == "__main__":
    # Test run
    agent = MetaAgent()
    print(agent.evaluate_performance())
