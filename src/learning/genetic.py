import random
import logging
import pandas as pd
import copy
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)

class GeneticOptimizer:
    """
    Implements a Genetic Algorithm to optimize strategy weights based on historical trade performance.
    """
    def __init__(self, population_size=20, generations=10, mutation_rate=0.1, crossover_rate=0.5, elite_size=2, mutation_range=0.5, confluence_threshold=0.7, fng_aggression_factor=0.1):
        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        self.elite_size = elite_size
        self.mutation_range = mutation_range
        self.confluence_threshold = confluence_threshold
        self.fng_aggression_factor = fng_aggression_factor
        # Layers that contribute to the directional score
        self.directional_layers = ['technical', 'sentiment', 'derivatives', 'onchain', 'echo', 'microstructure', 'vision', 'llm']
        # Volatility and Ecosystem act as filters/vetoes, but Ecosystem can also be a directional signal if configured.
        # In ConfluenceStrategy, Ecosystem is treated as a veto if -1, but can be part of the weighted sum?
        # Checking ConfluenceStrategy:
        # "if 'ecosystem' not in market_data: ... market_data['ecosystem'] = ... generate_signal()"
        # "directional_layers = [k for k in local_weights.keys() if k != 'volatility']"
        # So ecosystem IS a directional layer if it's in weights.
        # But wait, later: "if market_data.get('ecosystem') == -1: penalty = total_weight; score -= penalty"
        # This implies Ecosystem acts as a strong Veto/Penalty.
        # However, it is ALSO added to the weighted sum: "score += signal * weight".
        # So I need to replicate exactly that.

        # Ranges for weight initialization and mutation
        self.min_weight = 0.1
        self.max_weight = 3.0

    def optimize(self, trades_df: pd.DataFrame, initial_weights: Dict[str, float]) -> Dict[str, float]:
        """
        Runs the genetic algorithm to find optimal weights.

        :param trades_df: DataFrame containing historical trades and signal values.
        :param initial_weights: Dictionary of current weights to seed the population.
        :return: Optimized weights dictionary.
        """
        logger.info(f"Starting Genetic Optimization with {len(trades_df)} trades...")

        # 1. Initialize Population
        population = self._initialize_population(initial_weights)

        best_individual = initial_weights
        best_fitness = -float('inf')

        for generation in range(self.generations):
            # 2. Evaluate Fitness
            fitness_scores = []
            for individual in population:
                fitness = self._calculate_fitness(individual, trades_df)
                fitness_scores.append((fitness, individual))

            # Sort by fitness descending
            fitness_scores.sort(key=lambda x: x[0], reverse=True)

            current_best_fitness, current_best_individual = fitness_scores[0]

            if current_best_fitness > best_fitness:
                best_fitness = current_best_fitness
                best_individual = current_best_individual
                logger.debug(f"Gen {generation}: New best fitness {best_fitness:.2f}")
            else:
                logger.debug(f"Gen {generation}: Best fitness {current_best_fitness:.2f}")

            # 3. Selection (Elitism + Tournament)
            next_population = []

            # Elitism
            for i in range(self.elite_size):
                next_population.append(fitness_scores[i][1])

            # Fill the rest
            while len(next_population) < self.population_size:
                parent1 = self._tournament_selection(fitness_scores)
                parent2 = self._tournament_selection(fitness_scores)

                # 4. Crossover
                if random.random() < self.crossover_rate:
                    child1, child2 = self._crossover(parent1, parent2)
                else:
                    child1, child2 = parent1, parent2

                # 5. Mutation
                child1 = self._mutate(child1)

                next_population.append(child1)
                # We only need one child per pair iteration to fill one slot,
                # but let's just append child1. If we need 2, we can append child2 if space permits.
                if len(next_population) < self.population_size:
                    child2 = self._mutate(child2)
                    next_population.append(child2)

            population = next_population

        logger.info(f"Genetic Optimization complete. Best Fitness: {best_fitness:.2f}")
        return best_individual

    def _initialize_population(self, initial_weights: Dict[str, float]) -> List[Dict[str, float]]:
        population = []
        # Add the current weights as one individual (to ensure we don't get worse than what we have)
        population.append(initial_weights)

        # Create random variations
        for _ in range(self.population_size - 1):
            new_individual = initial_weights.copy()
            for key in new_individual:
                # Random perturbation
                if key in self.directional_layers or key == 'ecosystem':
                    # Note: ecosystem is in directional_layers check below
                    noise = random.uniform(-self.mutation_range, self.mutation_range)
                    new_val = new_individual[key] + noise
                    new_individual[key] = max(self.min_weight, min(self.max_weight, new_val))
            population.append(new_individual)
        return population

    def _calculate_fitness(self, weights: Dict[str, float], trades_df: pd.DataFrame) -> float:
        """
        Fitness = (Virtual Wins) - (Virtual Losses * 1.5)
        """
        wins = 0
        losses = 0

        # Base threshold from ConfluenceStrategy default
        base_threshold = self.confluence_threshold

        for _, row in trades_df.iterrows():
            # Extract signals
            signals = {}
            # Columns in trade_log match keys in weights mostly
            for key in weights.keys():
                if key in row:
                    val = row[key]
                    signals[key] = val if pd.notna(val) else 0
                else:
                    signals[key] = 0

            # --- Replicate ConfluenceStrategy Logic ---

            # Volatility Filter
            volatility_val = row.get('volatility', 1) # Default to 1 (safe) if missing
            if pd.notna(volatility_val) and volatility_val == 0:
                simulated_decision = 'NEUTRAL'
            else:
                # Microstructure Override
                micro_val = row.get('microstructure', 0)
                if pd.notna(micro_val) and micro_val == 1:
                    simulated_decision = 'LONG'
                elif pd.notna(micro_val) and micro_val == -1:
                    simulated_decision = 'SHORT'
                else:
                    # Score Calculation
                    score = 0.0
                    total_weight = 0.0

                    # Identify directional layers present in weights
                    # "directional_layers = [k for k in local_weights.keys() if k != 'volatility']"
                    current_directional = [k for k in weights.keys() if k != 'volatility']

                    for layer in current_directional:
                        sig = signals.get(layer, 0)
                        w = weights.get(layer, 1.0)
                        score += sig * w
                        total_weight += w

                    if total_weight == 0:
                        simulated_decision = 'NEUTRAL'
                    else:
                        # Ecosystem Veto
                        ecosystem_val = row.get('ecosystem', 0)
                        if pd.notna(ecosystem_val) and ecosystem_val == -1:
                            score -= total_weight # Penalty

                        normalized_score = score / total_weight

                        # F&G Adjustment
                        fng_val = row.get('fear_greed', 0)
                        aggression = self.fng_aggression_factor
                        adj_threshold = base_threshold
                        if pd.notna(fng_val):
                            if fng_val == 1:
                                adj_threshold = base_threshold * (1 - aggression)
                            elif fng_val == -1:
                                adj_threshold = base_threshold * (1 + aggression)

                        if normalized_score >= adj_threshold:
                            simulated_decision = 'LONG'
                        elif normalized_score <= -adj_threshold:
                            simulated_decision = 'SHORT'
                        else:
                            simulated_decision = 'NEUTRAL'

            # --- Compare with Actual Outcome ---
            actual_outcome = row['outcome'] # WIN, LOSS, PENDING
            actual_decision = row['decision'] # LONG, SHORT (recorded trades only)

            if actual_outcome == 'PENDING':
                continue # Skip pending trades for training

            # Deduce Price Movement
            # If actual LONG & WIN -> Up (+1)
            # If actual LONG & LOSS -> Down (-1)
            # If actual SHORT & WIN -> Down (-1)
            # If actual SHORT & LOSS -> Up (+1)

            movement = 0
            if actual_decision == 'LONG':
                movement = 1 if actual_outcome == 'WIN' else -1
            elif actual_decision == 'SHORT':
                movement = -1 if actual_outcome == 'WIN' else 1

            # Evaluate Simulated Decision
            if simulated_decision == 'LONG':
                if movement == 1:
                    wins += 1
                elif movement == -1:
                    losses += 1
            elif simulated_decision == 'SHORT':
                if movement == -1:
                    wins += 1
                elif movement == 1:
                    losses += 1
            # NEUTRAL -> No win, no loss

        return wins - (losses * 1.5)

    def _tournament_selection(self, fitness_scores: List[Tuple[float, Dict[str, float]]], tournament_size=3) -> Dict[str, float]:
        candidates = random.sample(fitness_scores, k=min(tournament_size, len(fitness_scores)))
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1]

    def _crossover(self, parent1: Dict[str, float], parent2: Dict[str, float]) -> Tuple[Dict[str, float], Dict[str, float]]:
        child1 = parent1.copy()
        child2 = parent2.copy()

        # Uniform crossover
        for key in parent1:
            if random.random() < 0.5:
                child1[key] = parent2[key]
                child2[key] = parent1[key]

        return child1, child2

    def _mutate(self, individual: Dict[str, float]) -> Dict[str, float]:
        mutated = individual.copy()
        for key in mutated:
            if random.random() < self.mutation_rate:
                noise = random.uniform(-self.mutation_range, self.mutation_range)
                new_val = mutated[key] + noise
                mutated[key] = max(self.min_weight, min(self.max_weight, new_val))
        return mutated
