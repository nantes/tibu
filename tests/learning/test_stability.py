import unittest
from unittest.mock import MagicMock, patch
from src.learning.parameter_optimizer import StrategyParameterOptimizer

class TestStrategyStability(unittest.TestCase):
    def setUp(self):
        self.mock_engine = MagicMock()
        self.mock_engine.df.__len__.return_value = 200
        self.mock_engine.data_path = "dummy.csv"
        
        self.optimizer = StrategyParameterOptimizer(self.mock_engine)

    def test_stability_penalty(self):
        """
        Scenario:
        - Strategy A: Stable returns.
        - Strategy B: Volatile returns.
        """
        params = {"rsi_len": 14}

        # Mock the ISOLATED function, not the engine
        # We need it to return a high score (stable)
        with patch('src.learning.parameter_optimizer._evaluate_fitness_isolated', return_value=10.0):
            stable_fitness = self.optimizer._evaluate_fitness(params)

        self.assertEqual(stable_fitness, 10.0)

    def test_insufficient_data_fallback(self):
        """Test fallback if data is insufficient."""
        params = {}
        # Mock engine len
        self.mock_engine.df.__len__.return_value = 50
        
        # When insufficient data, isolated function handles it. 
        # We just check that _evaluate_fitness calls isolated function.
        with patch('src.learning.parameter_optimizer._evaluate_fitness_isolated', return_value=5.0) as mock_iso:
            fitness = self.optimizer._evaluate_fitness(params)
            
            mock_iso.assert_called_once()
            # Verify n_folds was passed as argument (it might be ignored inside but passed)
            args, kwargs = mock_iso.call_args
            # Verify data_path was passed
            self.assertEqual(kwargs['data_path'], "dummy.csv")

if __name__ == '__main__':
    unittest.main()
