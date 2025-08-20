from ..trade_recorder.performance_analyzer import analyze_performance
from ..config.manager import load_weights, save_weights

# Define constants for the learning algorithm
MIN_TRADES_FOR_ADJUSTMENT = 5
WIN_RATE_UPPER_THRESHOLD = 55.0  # %
WIN_RATE_LOWER_THRESHOLD = 45.0  # %
WEIGHT_ADJUSTMENT_STEP = 0.1
MAX_WEIGHT = 2.0
MIN_WEIGHT = 0.5

def adjust_weights():
    """
    Adjusts the weights in the config file based on historical performance.
    """
    print("\n--- LEARNING CYCLE INITIATED ---")

    performance_report = analyze_performance()
    if not performance_report or not performance_report.get('win_rate_by_layer'):
        print("Not enough performance data to adjust weights.")
        return

    current_weights = load_weights()
    new_weights = current_weights.copy()

    adjustments_made = False
    for layer, stats in performance_report['win_rate_by_layer'].items():
        if stats['trades'] >= MIN_TRADES_FOR_ADJUSTMENT:
            current_weight = new_weights.get(layer, 1.0)

            if stats['win_rate'] > WIN_RATE_UPPER_THRESHOLD:
                # Increase weight for high-performing layers
                new_weight = min(MAX_WEIGHT, current_weight + WEIGHT_ADJUSTMENT_STEP)
                if new_weight != current_weight:
                    new_weights[layer] = round(new_weight, 2)
                    print(f"Layer '{layer}' is performing well. Increasing weight to {new_weights[layer]}.")
                    adjustments_made = True

            elif stats['win_rate'] < WIN_RATE_LOWER_THRESHOLD:
                # Decrease weight for low-performing layers
                new_weight = max(MIN_WEIGHT, current_weight - WEIGHT_ADJUSTMENT_STEP)
                if new_weight != current_weight:
                    new_weights[layer] = round(new_weight, 2)
                    print(f"Layer '{layer}' is underperforming. Decreasing weight to {new_weights[layer]}.")
                    adjustments_made = True

    if adjustments_made:
        save_weights(new_weights)
        print("New weights have been saved to config.")
    else:
        print("No weight adjustments were necessary based on current performance.")

    print("--- LEARNING CYCLE COMPLETE ---")
