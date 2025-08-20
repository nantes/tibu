import json

CONFIG_FILE_PATH = 'config.json'

def load_weights() -> dict:
    """
    Loads the signal weights from the config file.
    Returns default weights if the file doesn't exist or is invalid.
    """
    try:
        with open(CONFIG_FILE_PATH, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        # Return default weights if config is missing or corrupt
        return {
            "signal_narrative": 1.0,
            "signal_technical": 1.0,
            "signal_sentiment": 1.0,
            "signal_derivatives": 1.0,
            "signal_microstructure": 1.0
        }

def is_paper_trading_mode() -> bool:
    """
    Checks the config file to see if paper trading mode is active.
    Defaults to True (safe mode) if not found.
    """
    config = load_weights() # This function loads the whole config json
    return config.get('paper_trading_mode', True)

def save_weights(weights: dict):
    """
    Saves the given weights dictionary to the config file.
    """
    try:
        with open(CONFIG_FILE_PATH, 'w') as f:
            json.dump(weights, f, indent=4)
    except IOError as e:
        print(f"Error saving weights to config file: {e}")
