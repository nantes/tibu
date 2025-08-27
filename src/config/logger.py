import logging
import os

LOG_FILE = "data/tiburon_activity.log"

def setup_logger():
    """
    Configures the root logger for the application.
    """
    # Ensure the data directory exists for the log file
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - [%(levelname)s] - %(name)s - (%(funcName)s) - %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, mode='a'), # Append to the log file
            logging.StreamHandler() # Output to console
        ]
    )

    # Silence overly verbose libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("backtesting").setLevel(logging.WARNING)

    # Use the logger to announce its own configuration
    logger = logging.getLogger(__name__)
    logger.info(f"Logger configured. Activity will be logged to console and {LOG_FILE}")
