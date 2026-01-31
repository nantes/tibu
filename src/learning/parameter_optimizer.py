import random
import logging
import pandas as pd
from typing import Dict, List, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from src.backtesting.engine import BacktestEngine

logger = logging.getLogger(__name__)

class StrategyParameterOptimizer:
    """
    Optimizes strategy parameters (like rsi_len, sma_len) using a Genetic Algorithm
    and running backtests to evaluate fitness.
    """
    def __init__(self, backtest_engine: 'BacktestEngine', population_size=10, generations=5, mutation_rate=0.2, crossover_rate=0.5, elite_size=2):
        self.backtest_engine = backtest_engine
        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        self.elite_size = elite_size
        self.current_regime = None

        # Parameter Ranges
        self.param_ranges = {
            "rsi_len": (7, 21),
            "sma_len": (10, 200),
            "bband_len": (10, 50),
            "confluence_n_signals": (1, 3)
        }

    def optimize(self, regime: str) -> Dict[str, int]:
        """
        Runs the genetic optimization for a specific regime.
        """
        self.current_regime = regime
        logger.info(f"Starting Parameter Optimization for regime '{regime}'...")

        # 1. Initialize Population
        population = self._initialize_population()

        best_individual = population[0]
        best_fitness = -float('inf')

        for generation in range(self.generations):
            logger.info(f"Generation {generation+1}/{self.generations}")

            # 2. Evaluate Fitness
            fitness_scores = []
            for individual in population:
                fitness = self._evaluate_fitness(individual)
                fitness_scores.append((fitness, individual))

            # Sort by fitness descending
            fitness_scores.sort(key=lambda x: x[0], reverse=True)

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
        return best_individual

    def _initialize_population(self) -> List[Dict[str, int]]:
        population = []
        for _ in range(self.population_size):
            individual = {}
            for param, (min_val, max_val) in self.param_ranges.items():
                individual[param] = random.randint(min_val, max_val)
            population.append(individual)
        return population

    def _evaluate_fitness(self, params: Dict[str, int]) -> float:
        """
        Runs a backtest with the given parameters and returns a fitness score.
        Score = Total Return * (1 - Max Drawdown)
        """
        # Run backtest with overrides
        # We must wrap the parameters in a dict keyed by the regime, so BacktestConfigManager detects it properly
        overrides = {self.current_regime: params} if self.current_regime else params
        results = self.backtest_engine.run(strategy_params_overrides=overrides, learning_enabled=False)

        if not results:
            return -float('inf')

        total_return = results.get('total_return', 0)
        max_drawdown = results.get('max_drawdown', 0) / 100.0 # Convert from percentage 0-100 to 0-1

        # Penalize negative returns heavily
        if total_return < 0:
            return total_return * (1 + max_drawdown)

        # Reward return, penalize drawdown
        # Risk-Adjusted Return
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
            if random.random() < self.mutation_rate:
                min_val, max_val = self.param_ranges[key]
                # Small random change
                change = random.choice([-1, 1, -2, 2])
                new_val = mutated[key] + change
                mutated[key] = max(min_val, min(max_val, new_val))
        return mutated
