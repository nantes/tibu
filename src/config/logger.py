import logging
import os
import sys

LOG_FILE = "data/tiburon_activity.log"

def setup_logger():
    """
    Configures the root logger for the application.
    Force UTF-8 to handle emojis in logs on Windows.
    """
    # Ensure the data directory exists for the log file
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    # Force standard streams to UTF-8 on Windows
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stderr.reconfigure(encoding='utf-8')
        except Exception:
            pass

    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - [%(levelname)s] - %(name)s - (%(funcName)s) - %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, mode='a', encoding='utf-8'), # Force UTF-8 for file
            logging.StreamHandler(sys.stdout) # Explicitly use stdout which we reconfigured
        ]
    )

    # Silence overly verbose libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("backtesting").setLevel(logging.WARNING)

    # Use the logger to announce its own configuration
    logger = logging.getLogger(__name__)
    logger.info(f"Logger configured. Activity will be logged to console and {LOG_FILE}")
