import time
import psutil
import logging
import os

# Setup logger
logger = logging.getLogger(__name__)

class PerformanceMonitor:
    """
    Monitors system resource usage (CPU, Memory) and execution time for specific contexts.
    """
    def __init__(self):
        self.process = psutil.Process(os.getpid())
        self.timers = {}
        # Prime the CPU usage calculator (requires an interval or two calls)
        self.process.cpu_percent(interval=None)

    def start_timer(self, key: str):
        """Starts a timer for a given key."""
        self.timers[key] = time.time()

    def stop_timer(self, key: str) -> float:
        """Stops the timer for a given key and returns the duration in seconds."""
        start_time = self.timers.pop(key, None)
        if start_time:
            return time.time() - start_time
        return 0.0

    def get_resource_usage(self):
        """Returns the current process CPU percent and Memory usage in MB."""
        # interval=None compares to last call (which was in __init__ or previous call)
        cpu_percent = self.process.cpu_percent(interval=None)
        memory_info = self.process.memory_info()
        memory_mb = memory_info.rss / (1024 * 1024)
        return cpu_percent, memory_mb

    def log_performance(self, context: str, duration: float = None, save_to_db: bool = True):
        """Logs the current performance metrics with an optional duration context."""
        cpu, mem = self.get_resource_usage()
        msg = f"PERF [{context}] - CPU: {cpu:.1f}%, Mem: {mem:.1f}MB"
        if duration is not None:
            msg += f", Time: {duration:.4f}s"
        logger.info(msg)

        if save_to_db:
            try:
                from src.database.manager import save_system_metrics
                save_system_metrics(cpu, mem, context, duration)
            except Exception as e:
                logger.debug(f"Failed to persist system metrics: {e}")
