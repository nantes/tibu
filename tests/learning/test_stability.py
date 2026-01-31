import unittest
from unittest.mock import MagicMock
import pandas as pd
import numpy as np
from src.learning.parameter_optimizer import StrategyParameterOptimizer

class TestStrategyStability(unittest.TestCase):
    def setUp(self):
        self.mock_engine = MagicMock()

        # Mock DataFrame index for date calculations
        dates = pd.date_range(start="2023-01-01", periods=120, freq="1h")

        # Create a mock df
        mock_df = MagicMock()
        mock_df.index = dates
        mock_df.empty = False
        mock_df.__len__.return_value = 120
        self.mock_engine.df = mock_df

        # Initialize Optimizer with 3 folds and penalty 1.0
        self.optimizer = StrategyParameterOptimizer(self.mock_engine, n_folds=3, stability_penalty=1.0)

    def test_stability_penalty(self):
        """
        Scenario:
        - Strategy A: Returns 10, 10, 10. Mean=10, Std=0. Fitness = 10.
        - Strategy B: Returns 0, 10, 20. Mean=10, Std=10. Fitness = 0.
        """

        # Stable Results (Risk Adjusted Return = 10)
        stable_side_effect = [
            {'total_return': 10, 'max_drawdown': 0},
            {'total_return': 10, 'max_drawdown': 0},
            {'total_return': 10, 'max_drawdown': 0}
        ]

        unstable_side_effect = [
            {'total_return': 0, 'max_drawdown': 0},
            {'total_return': 10, 'max_drawdown': 0},
            {'total_return': 20, 'max_drawdown': 0}
        ]

        # Test Stable
        self.mock_engine.run.side_effect = stable_side_effect
        params = {"rsi_len": 14}
        stable_fitness = self.optimizer._evaluate_fitness(params)

        self.assertEqual(self.mock_engine.run.call_count, 3)
        self.assertAlmostEqual(stable_fitness, 10.0)

        # Test Unstable
        self.mock_engine.run.reset_mock()
        self.mock_engine.run.side_effect = unstable_side_effect
        unstable_fitness = self.optimizer._evaluate_fitness(params)

        self.assertEqual(self.mock_engine.run.call_count, 3)

        # Mean = 10. Std of (0, 10, 20) is sqrt((100+0+100)/2) = sqrt(100) = 10.
        # Fitness = 10 - (10 * 1.0) = 0.
        self.assertAlmostEqual(unstable_fitness, 0.0)

        # Verify Stable > Unstable
        self.assertGreater(stable_fitness, unstable_fitness)

    def test_insufficient_data_fallback(self):
        """Test fallback to single run if data is insufficient."""
        # Mock df len < 100
        self.mock_engine.df.__len__.return_value = 50

        self.mock_engine.run.return_value = {'total_return': 5, 'max_drawdown': 0}
        self.mock_engine.run.side_effect = None # Reset side effect

        fitness = self.optimizer._evaluate_fitness({})

        # Should call run once with None dates
        self.mock_engine.run.assert_called_once()
        args, kwargs = self.mock_engine.run.call_args
        self.assertIsNone(kwargs['start_date'])
        self.assertIsNone(kwargs['end_date'])
        self.assertEqual(fitness, 5.0)

if __name__ == '__main__':
    unittest.main()
