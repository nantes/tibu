from src.trade_recorder.performance_analyzer import analyze_performance
from src.config.manager import load_weights, save_weights

# Define constants for the learning algorithm
MIN_TRADES_FOR_ADJUSTMENT = 5
WIN_RATE_UPPER_THRESHOLD = 55.0  # %
WIN_RATE_LOWER_THRESHOLD = 45.0  # %
MAX_WEIGHT = 2.0
MIN_WEIGHT = 0.5

def adjust_weights():
    """
    Adjusts weights using an incremental, normalized method based on performance.
    """
    print("\n--- LEARNING CYCLE INITIATED ---")

    config = load_weights()
    learning_rate = config.get('learning_rate', 0.05)
    current_weights = config.get('weights', {})

    performance_report = analyze_performance()
    if not performance_report or not performance_report.get('win_rate_by_layer'):
        print("Not enough performance data to adjust weights.")
        return

    new_weights = current_weights.copy()
    initial_total_weight = sum(current_weights.values())

    adjustments_made = False
    for layer, stats in performance_report['win_rate_by_layer'].items():
        if stats['trades'] >= MIN_TRADES_FOR_ADJUSTMENT:
            current_weight = new_weights.get(layer, 1.0)

            if stats['win_rate'] > WIN_RATE_UPPER_THRESHOLD:
                # Increase weight incrementally
                new_weight = current_weight * (1 + learning_rate)
                if new_weight != current_weight:
                    new_weights[layer] = new_weight
                    print(f"Layer '{layer}' is performing well. Proposing weight increase.")
                    adjustments_made = True

            elif stats['win_rate'] < WIN_RATE_LOWER_THRESHOLD:
                # Decrease weight incrementally
                new_weight = current_weight * (1 - learning_rate)
                if new_weight != current_weight:
                    new_weights[layer] = new_weight
                    print(f"Layer '{layer}' is underperforming. Proposing weight decrease.")
                    adjustments_made = True

    if adjustments_made:
        # Normalize weights to keep their sum constant
        current_total_weight = sum(new_weights.values())
        if current_total_weight > 0:
            for layer in new_weights:
                # Scale weight and apply caps
                adjusted_weight = (new_weights[layer] / current_total_weight) * initial_total_weight
                capped_weight = max(MIN_WEIGHT, min(MAX_WEIGHT, adjusted_weight))
                new_weights[layer] = round(capped_weight, 3)

        config['weights'] = new_weights
        save_weights(config)
        print(f"New weights have been calculated and saved: {new_weights}")
    else:
        print("No weight adjustments were necessary based on current performance.")

    print("--- LEARNING CYCLE COMPLETE ---")
