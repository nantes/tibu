import time
import logging
from functools import wraps

logger = logging.getLogger(__name__)

def retry_with_backoff(retries=3, backoff_in_seconds=2):
    """Decorator for exponential backoff retries."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            x = 0
            while True:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if x == retries:
                        logger.error(f"Failed '{func.__name__}' after {retries} retries. Error: {e}")
                        raise
                    sleep = (backoff_in_seconds * 2 ** x)
                    logger.warning(f"Retrying '{func.__name__}' ({x+1}/{retries}) in {sleep}s... Error: {e}")
                    time.sleep(sleep)
                    x += 1
        return wrapper
    return decorator
