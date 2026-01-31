import pytest
from unittest.mock import MagicMock
from src.learning.parameter_optimizer import StrategyParameterOptimizer

class TestStrategyParameterOptimizerFloats:

    def test_initialization_floats(self):
        mock_engine = MagicMock()
        optimizer = StrategyParameterOptimizer(mock_engine, population_size=10)

        # Override ranges to test specifically float behavior
        optimizer.param_ranges = {
            "float_param": (0.5, 1.5),
            "int_param": (1, 10)
        }

        population = optimizer._initialize_population()

        assert len(population) == 10
        for individual in population:
            assert isinstance(individual["float_param"], float)
            assert 0.5 <= individual["float_param"] <= 1.5
            assert isinstance(individual["int_param"], int)
            assert 1 <= individual["int_param"] <= 10

    def test_mutation_floats(self):
        mock_engine = MagicMock()
        optimizer = StrategyParameterOptimizer(mock_engine, population_size=1, mutation_rate=1.0) # Force mutation

        optimizer.param_ranges = {
            "float_param": (0.0, 10.0)
        }

        individual = {"float_param": 5.0}

        # Run mutation multiple times to check range
        for _ in range(50):
            mutated = optimizer._mutate(individual)
            assert isinstance(mutated["float_param"], float)
            assert 0.0 <= mutated["float_param"] <= 10.0

            # Check step size (approx 10% of range = 1.0)
            diff = abs(mutated["float_param"] - 5.0)
            assert diff <= 1.0001

    def test_default_params_contain_floats(self):
        mock_engine = MagicMock()
        optimizer = StrategyParameterOptimizer(mock_engine)

        population = optimizer._initialize_population()
        first = population[0]

        assert "volatility_min_threshold" in first
        assert isinstance(first["volatility_min_threshold"], float)
        assert isinstance(first["sl_atr_multiplier"], float)
