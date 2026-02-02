import random
import logging
import pandas as pd
import concurrent.futures
import tempfile
import os
import shutil
import pickle
import hashlib
from typing import Dict, List, Tuple, TYPE_CHECKING, Any

from src.database.manager import initialize_database

if TYPE_CHECKING:
    from src.backtesting.engine import BacktestEngine

logger = logging.getLogger(__name__)

class StrategyParameterOptimizer:
    """
    Optimizes strategy parameters (like rsi_len, sma_len) using a Genetic Algorithm
    and running backtests to evaluate fitness.
    """
    def __init__(self, backtest_engine: 'BacktestEngine', population_size=10, generations=5, mutation_rate=0.2, crossover_rate=0.5, elite_size=2, n_folds=3, stability_penalty=0.5, min_mutation_rate=0.05, max_mutation_rate=0.5):
        self.backtest_engine = backtest_engine
        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        self.elite_size = elite_size
        self.n_folds = n_folds
        self.stability_penalty = stability_penalty
        self.min_mutation_rate = min_mutation_rate
        self.max_mutation_rate = max_mutation_rate
        self.current_mutation_rate = mutation_rate
        self.current_regime = None

        # Parameter Ranges
        # Note: If values are float, the optimizer will treat them as continuous parameters.
        # If values are list, the optimizer will treat them as categorical parameters.
        self.param_ranges = {
            "rsi_len": (7, 21),
            "sma_len": (10, 200),
            "bband_len": (10, 50),
            "confluence_n_signals": (1, 3),
            "secondary_rsi_overbought": (65, 85),
            "secondary_rsi_oversold": (15, 35),
            # Floating point parameters
            "volatility_min_threshold": (0.5, 3.0),
            "volatility_max_threshold": (3.0, 15.0),
            "sl_atr_multiplier": (1.0, 5.0),
            "tp_atr_multiplier": (1.0, 10.0),
            # Logic Switches (0=False, 1=True)
            "use_volatility_filter": (0, 1),
            # use_abyssal_override removed, replaced by abyssal_vision_mode
            "use_echo_signal": (0, 1),
            "use_sentiment_frenzy": (0, 1),
            "use_ecosystem_veto": (0, 1),
            "use_timeframe_alignment": (0, 1),
            # Adaptive Logic Modes
            "whale_event_reaction": ["evade", "ignore"],
            "abyssal_vision_mode": ["absolute_override", "booster", "off"],
            # Prompt Optimization (Categorical)
            "risk_analyst_style": ["paranoid", "rational"],
            "growth_analyst_style": ["aggressive", "sustainable"],
            # Whale Strategy Parameters
            "whale_shadow_threshold": (2.0, 5.0),
            "whale_volatility_sensitivity": (0.1, 1.0),
            # Vision Sense Parameters
            "vision_window": (3, 10),
            "vision_tolerance": (0.005, 0.05)
        }

    def optimize(self, regime: str, suggestions: Dict[str, Any] = None) -> Tuple[Dict[str, Any], float, Dict[str, Any]]:
        """
        Runs the genetic optimization for a specific regime.
        Returns (best_params, best_fitness, metrics).
        """
        self.current_regime = regime
        logger.info(f"Starting Parameter Optimization for regime '{regime}'...")
        if suggestions:
            logger.info(f"Injecting LLM Suggestions into initial population: {suggestions}")

        # Initialize fitness cache for this run
        # Key: tuple(sorted(items)), Value: fitness score
        self.fitness_cache = {}

        # Load persistent cache if available
        persistent_cache = self._load_persistent_cache()
        if persistent_cache:
            self.fitness_cache.update(persistent_cache)
            logger.info(f"Loaded {len(persistent_cache)} entries from persistent cache.")

        # 1. Initialize Population
        population = self._initialize_population(suggestions)

        best_individual = population[0]
        best_fitness = -float('inf')

        # Use ProcessPoolExecutor for parallel fitness evaluation
        # We limit workers to avoid excessive memory usage if population/df is huge
        max_workers = os.cpu_count() or 1

        with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers) as executor:
            for generation in range(self.generations):
                logger.info(f"Generation {generation+1}/{self.generations} | Mutation Rate: {self.current_mutation_rate:.2f}")

                # 2. Evaluate Fitness (Parallel with Caching)
                fitness_scores = []
                futures = {}

                # Check cache first
                for ind in population:
                    ind_key = tuple(sorted(ind.items()))
                    if ind_key in self.fitness_cache:
                        # Cache Hit
                        fitness_scores.append((self.fitness_cache[ind_key], ind))
                    else:
                        # Cache Miss - Submit to executor
                        future = executor.submit(self._evaluate_fitness_isolated, ind)
                        futures[future] = ind

                # Collect new results
                if futures:
                    for future in concurrent.futures.as_completed(futures):
                        ind = futures[future]
                        try:
                            fitness = future.result()

                            # Update Cache
                            ind_key = tuple(sorted(ind.items()))
                            self.fitness_cache[ind_key] = fitness

                            fitness_scores.append((fitness, ind))
                        except Exception as e:
                            logger.error(f"Error evaluating individual in generation {generation}: {e}", exc_info=True)
                            fitness_scores.append((-float('inf'), ind))

                # Sort by fitness descending
                fitness_scores.sort(key=lambda x: x[0], reverse=True)

            # --- Adaptive Mutation Logic ---
            if len(fitness_scores) > 1:
                scores = [s[0] for s in fitness_scores]
                mean_score = sum(scores) / len(scores)
                variance = sum((x - mean_score) ** 2 for x in scores) / len(scores)
                std_dev = variance ** 0.5

                # If population is too homogeneous (low diversity), increase mutation
                if std_dev < 1.0:
                    self.current_mutation_rate = min(self.max_mutation_rate, self.current_mutation_rate * 1.5)
                    logger.info(f"Diversity low (std={std_dev:.2f}). Boosting mutation rate to {self.current_mutation_rate:.2f}")
                else:
                    self.current_mutation_rate = max(self.min_mutation_rate, self.current_mutation_rate * 0.9)

            current_best_fitness, current_best_individual = fitness_scores[0]

            if current_best_fitness > best_fitness:
                best_fitness = current_best_fitness
                best_individual = current_best_individual
                logger.info(f"New best fitness: {best_fitness:.2f} | Params: {best_individual}")

            # 3. Selection
            next_population = []

            # Elitism
            for i in range(self.elite_size):
                if i < len(fitness_scores):
                    next_population.append(fitness_scores[i][1])

            # Fill rest
            while len(next_population) < self.population_size:
                parent1 = self._tournament_selection(fitness_scores)
                parent2 = self._tournament_selection(fitness_scores)

                # Crossover
                if random.random() < self.crossover_rate:
                    child1, child2 = self._crossover(parent1, parent2)
                else:
                    child1, child2 = parent1, parent2

                # Mutation
                child1 = self._mutate(child1)

                next_population.append(child1)
                if len(next_population) < self.population_size:
                    child2 = self._mutate(child2)
                    next_population.append(child2)

            population = next_population

        logger.info(f"Optimization complete. Best Params: {best_individual} (Fitness: {best_fitness:.2f})")

        # Save persistent cache
        self._save_persistent_cache()

        metrics = {
            "final_mutation_rate": self.current_mutation_rate,
            "generations_completed": self.generations
        }

        return best_individual, best_fitness, metrics

    def _get_data_signature(self) -> str:
        """
        Generates a unique hash based on the current regime and data characteristics.
        """
        df = self.backtest_engine.df
        if df is None or df.empty:
            return "empty"

        data_str = f"{self.current_regime}_{len(df)}_{df.index[0]}_{df.index[-1]}"
        return hashlib.md5(data_str.encode()).hexdigest()

    def _get_cache_path(self) -> str:
        """
        Returns the file path for the persistent cache based on data signature.
        Ensures the cache directory exists.
        """
        signature = self._get_data_signature()
        cache_dir = os.path.join("data", "cache")
        os.makedirs(cache_dir, exist_ok=True)
        return os.path.join(cache_dir, f"optimizer_fitness_{signature}.pkl")

    def _load_persistent_cache(self) -> Dict[Tuple, float]:
        """
        Loads the persistent cache from disk if it exists.
        """
        try:
            path = self._get_cache_path()
            if os.path.exists(path):
                with open(path, "rb") as f:
                    return pickle.load(f)
        except Exception as e:
            logger.warning(f"Failed to load persistent cache: {e}")
        return {}

    def _save_persistent_cache(self):
        """
        Saves the current fitness cache to disk.
        """
        try:
            path = self._get_cache_path()
            with open(path, "wb") as f:
                pickle.dump(self.fitness_cache, f)
            logger.info(f"Saved persistent cache to {path}")
        except Exception as e:
            logger.error(f"Failed to save persistent cache: {e}")

    def _initialize_population(self, suggestions: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        population = []
        # Bias factor: 50% of population is influenced by suggestions
        bias_count = self.population_size // 2 if suggestions else 0

        for i in range(self.population_size):
            individual = {}
            use_suggestion = i < bias_count

            for param, global_range in self.param_ranges.items():
                range_val = global_range

                # If suggestion available and we are in biased portion
                if use_suggestion and param in suggestions:
                    suggested_val = suggestions[param]

                    # Validate and override range
                    if isinstance(global_range, list):
                        # Categorical: If suggestion is valid, force it
                        if suggested_val in global_range:
                            individual[param] = suggested_val
                            continue
                    elif isinstance(global_range, tuple):
                        # Numerical: suggestions might be [min, max]
                        if isinstance(suggested_val, list) and len(suggested_val) == 2:
                            s_min, s_max = suggested_val
                            # Clamp to global bounds
                            g_min, g_max = global_range
                            eff_min = max(g_min, s_min)
                            eff_max = min(g_max, s_max)

                            if eff_min <= eff_max:
                                range_val = (eff_min, eff_max)

                # Standard generation using range_val
                if isinstance(range_val, list):
                    # Categorical parameter
                    individual[param] = random.choice(range_val)
                elif isinstance(range_val, tuple):
                    min_val, max_val = range_val
                    if isinstance(min_val, float) or isinstance(max_val, float):
                        val = random.uniform(min_val, max_val)
                        individual[param] = round(val, 2)
                    else:
                        individual[param] = random.randint(min_val, max_val)
            population.append(individual)
        return population

    def _evaluate_fitness_isolated(self, individual: Dict[str, Any]) -> float:
        """
        Wrapper to run fitness evaluation in isolation (temp directory).
        This method is designed to be run in a separate process.
        """
        try:
            # Create temp dir for this evaluation
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_db_path = os.path.join(temp_dir, "temp_backtest.db")
                temp_wallet_path = os.path.join(temp_dir, "temp_wallet.json")

                # Initialize DB Schema (empty tables)
                initialize_database(temp_db_path)

                # Run fitness evaluation using isolated paths
                return self._evaluate_fitness(individual, isolated_db_path=temp_db_path, isolated_wallet_path=temp_wallet_path)
        except Exception as e:
            logger.error(f"Failed in _evaluate_fitness_isolated: {e}", exc_info=True)
            return -float('inf')

    def _evaluate_fitness(self, params: Dict[str, Any], isolated_db_path: str = None, isolated_wallet_path: str = None) -> float:
        """
        Runs backtests using K-Fold Block Cross-Validation and returns a stability-adjusted fitness score.
        Score = Mean(Score_i) - (Std(Score_i) * stability_penalty)
        """
        df = self.backtest_engine.df
        if df is None or df.empty:
            return -float('inf')

        total_rows = len(df)
        if total_rows < 100 or self.n_folds <= 1:
            return self._run_single_backtest(params, None, None, isolated_db_path, isolated_wallet_path)

        scores = []
        start_time = df.index.min()
        end_time = df.index.max()
        total_duration = end_time - start_time
        fold_duration = total_duration / self.n_folds

        for i in range(self.n_folds):
            fold_start = start_time + (fold_duration * i)
            fold_end = start_time + (fold_duration * (i + 1))

            # Ensure last fold covers everything up to end
            if i == self.n_folds - 1:
                fold_end = end_time

            score = self._run_single_backtest(params, fold_start, fold_end, isolated_db_path, isolated_wallet_path)
            if score != -float('inf'):
                scores.append(score)

        if not scores:
            return -float('inf')

        mean_score = sum(scores) / len(scores)
        std_dev = 0
        if len(scores) > 1:
            variance = sum((x - mean_score) ** 2 for x in scores) / (len(scores) - 1)
            std_dev = variance ** 0.5

        # Stability Adjusted Fitness
        fitness = mean_score - (std_dev * self.stability_penalty)
        return fitness

    def _run_single_backtest(self, params, start_date, end_date, isolated_db_path=None, isolated_wallet_path=None):
        overrides = {self.current_regime: params} if self.current_regime else params
        results = self.backtest_engine.run(
            strategy_params_overrides=overrides,
            learning_enabled=False,
            start_date=start_date,
            end_date=end_date,
            isolated_db_path=isolated_db_path,
            isolated_wallet_path=isolated_wallet_path
        )

        if not results:
            return -float('inf')

        total_return = results.get('total_return', 0)
        max_drawdown = results.get('max_drawdown', 0) / 100.0

        if total_return < 0:
            return total_return * (1 + max_drawdown)

        score = total_return * (1 - max_drawdown)
        return score

    def _tournament_selection(self, fitness_scores, tournament_size=3):
        candidates = random.sample(fitness_scores, k=min(tournament_size, len(fitness_scores)))
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1]

    def _crossover(self, parent1, parent2):
        child1 = parent1.copy()
        child2 = parent2.copy()

        # Uniform crossover
        for key in parent1:
            if random.random() < 0.5:
                child1[key] = parent2[key]
                child2[key] = parent1[key]
        return child1, child2

    def _mutate(self, individual):
        mutated = individual.copy()
        for key in mutated:
            if random.random() < self.current_mutation_rate:
                range_val = self.param_ranges[key]

                if isinstance(range_val, list):
                    # Categorical mutation: Pick a random value from the list
                    mutated[key] = random.choice(range_val)
                elif isinstance(range_val, tuple):
                    min_val, max_val = range_val
                    if isinstance(min_val, float) or isinstance(max_val, float):
                        # Float mutation: Add gaussian noise or small step
                        step = (max_val - min_val) * 0.1 # 10% of range step
                        change = random.uniform(-step, step)
                        new_val = mutated[key] + change
                        mutated[key] = round(max(min_val, min(max_val, new_val)), 2)
                    else:
                        # Integer mutation
                        change = random.choice([-1, 1, -2, 2])
                        new_val = mutated[key] + change
                        mutated[key] = max(min_val, min(max_val, new_val))

        return mutated
