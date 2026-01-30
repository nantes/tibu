import pytest
import pandas as pd
from src.learning.genetic import GeneticOptimizer

def test_genetic_optimizer_improvement():
    """
    Tests that the genetic optimizer correctly identifies a winning signal (Technical)
    and increases its weight relative to a losing signal (Sentiment).
    """
    trades = []
    # Create a scenario where Technical is always correct and Sentiment is always wrong.
    for i in range(20):
        # Scenario 1: Market goes UP.
        # Technical: 1 (Correct)
        # Sentiment: -1 (Wrong)
        # Decision: LONG -> WIN
        trades.append({
            'technical': 1,
            'sentiment': -1,
            'decision': 'LONG',
            'outcome': 'WIN',
            'volatility': 1,
            'microstructure': 0,
            'ecosystem': 0,
            'fear_greed': 0,
            'derivatives': 0,
            'onchain': 0,
            'echo': 0,
            'vision': 0,
            'llm': 0
        })

        # Scenario 2: Market goes DOWN.
        # Technical: -1 (Correct)
        # Sentiment: 1 (Wrong)
        # Decision: SHORT -> WIN
        trades.append({
            'technical': -1,
            'sentiment': 1,
            'decision': 'SHORT',
            'outcome': 'WIN',
            'volatility': 1,
            'microstructure': 0,
            'ecosystem': 0,
            'fear_greed': 0,
            'derivatives': 0,
            'onchain': 0,
            'echo': 0,
            'vision': 0,
            'llm': 0
        })

    df = pd.DataFrame(trades)

    initial_weights = {'technical': 1.0, 'sentiment': 1.0, 'derivatives': 1.0}

    # Run optimizer with enough generations and larger mutation range to converge
    optimizer = GeneticOptimizer(population_size=20, generations=30, mutation_rate=0.3, mutation_range=1.0)
    new_weights = optimizer.optimize(df, initial_weights)

    print(f"Initial: {initial_weights}")
    print(f"New: {new_weights}")

    # Technical should be favored
    assert new_weights['technical'] > new_weights['sentiment']
    # Ideally technical > 1.0 and sentiment < 1.0
    assert new_weights['technical'] >= 1.0
    assert new_weights['sentiment'] <= 1.0

def test_optimizer_empty_data():
    """Test handling of empty dataframe."""
    df = pd.DataFrame()
    initial_weights = {'technical': 1.0}
    optimizer = GeneticOptimizer()
    # Should probably return initial weights or handle gracefully
    # The current implementation iterates rows, so fitness will be 0 for all.
    # If all fitness 0, it should return initial_weights (since we seed population with it)
    new_weights = optimizer.optimize(df, initial_weights)
    assert new_weights == initial_weights

def test_volatility_filter_fitness():
    """
    Test that volatility=0 results in NEUTRAL decision in fitness calculation.
    """
    optimizer = GeneticOptimizer()
    weights = {'technical': 1.0}

    # Case: Tech signal is 1 (LONG). But Volatility is 0. Should be NEUTRAL.
    # If actual outcome was WIN (price up), and we stayed NEUTRAL, we missed a win (no score change).
    # If we ignored volatility, we would have LONG -> WIN (+1 score).
    # So if the optimizer works correctly, it should NOT gain score from this trade.

    trades = [{
        'technical': 1,
        'decision': 'LONG', # In reality, bot wouldn't trade, but let's say we forced it or logged it differently
        'outcome': 'WIN',
        'volatility': 0,
        'microstructure': 0,
        'ecosystem': 0,
        'fear_greed': 0
    }]
    df = pd.DataFrame(trades)

    fitness = optimizer._calculate_fitness(weights, df)
    # Fitness should be 0 because Simulated Decision is NEUTRAL (due to vol=0), so no Win counted.
    assert fitness == 0
