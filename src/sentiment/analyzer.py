import importlib
import logging
import os
import pickle
from collections import deque
import time
import pandas as pd

from src.config.manager import ConfigManager

STATE_FILE = "data/sentiment_analyzer.pkl"
logger = logging.getLogger(__name__)

# Specific Panic Triggers for NEXUS
PANIC_TRIGGERS = ["sec", "ban", "war", "inflation", "hack", "peg", "insolvency", "depeg"]

class SentimentAnalyzer:
    """
    NEXUS Sentiment Analyzer.
    This module is no longer a general sentiment reader. It is a high-frequency
    panic and anomaly detector. Its sole purpose is to detect sudden spikes in
    panic-related keywords, which signal potential market shocks.
    """

    def __init__(self, db_file: str = None):
        logger.debug("Initializing NEXUS Panic Analyzer...")
        self.config_manager = ConfigManager()

        # Load the entire sentiment configuration block
        sentiment_config = self.config_manager.get_sentiment_config()
        self.sources = sentiment_config.get('sources', [])
        self.source_configs = {source: sentiment_config.get(source, {}) for source in self.sources}

        # State for panic detection: a deque of (timestamp, keyword_count) tuples
        self.panic_history = deque(maxlen=120)  # Store ~2 hours of 1-min data points
        self.load_state()
        logger.debug("NEXUS Panic Analyzer initialized.")

    def save_state(self):
        """Saves the analyzer's state to a file."""
        logger.debug("Saving Panic Analyzer state...")
        try:
            with open(STATE_FILE, 'wb') as f:
                state = {
                    'panic_history': list(self.panic_history)
                }
                pickle.dump(state, f)
            logger.info(f"Panic Analyzer state saved to {STATE_FILE}")
        except Exception as e:
            logger.error(f"Failed to save Panic Analyzer state: {e}", exc_info=True)

    def load_state(self) -> bool:
        """Loads the analyzer's state from a file."""
        logger.debug("Loading Panic Analyzer state...")
        if not os.path.exists(STATE_FILE):
            logger.info(f"State file not found at {STATE_FILE}. Starting with a fresh history.")
            return False
        try:
            with open(STATE_FILE, 'rb') as f:
                state = pickle.load(f)
            self.panic_history = deque(state.get('panic_history', []), maxlen=120)
            logger.info("Panic Analyzer state loaded successfully.")
            return True
        except Exception as e:
            logger.critical(f"Failed to load state from {STATE_FILE}, deleting corrupt file. Error: {e}", exc_info=True)
            # If the file is corrupt, we remove it to start fresh next time.
            try:
                os.remove(STATE_FILE)
            except OSError as oe:
                logger.error(f"Error removing corrupt state file {STATE_FILE}: {oe}")
            return False

    def _count_panic_keywords(self, **kwargs) -> int:
        """
        Fetches content from all configured sources and counts occurrences of panic keywords.
        """
        total_panic_count = 0
        logger.info(f"Fetching from sentiment sources for panic keyword count: {self.sources}")

        for source in self.sources:
            try:
                module_path = f'src.sentiment.fetchers.{source}_fetcher'
                fetcher_module = importlib.import_module(module_path)

                fetcher_args = {}
                source_config = self.source_configs.get(source, {})
                if source == 'newsapi':
                    # For news, we search for the asset name PLUS any panic trigger for efficiency
                    asset_name = kwargs.get('asset_slug', 'market')
                    query = f'"{asset_name}" AND ({ " OR ".join(PANIC_TRIGGERS) })'
                    fetcher_args['query'] = query

                # The fetcher is expected to return a list of texts (e.g., headlines, tweets)
                # We adapt the call to a new function `get_texts`
                texts = fetcher_module.get_texts(**fetcher_args)

                if texts:
                    source_count = 0
                    for text in texts:
                        # Count occurrences of any panic trigger in the text (case-insensitive)
                        source_count += sum(1 for trigger in PANIC_TRIGGERS if trigger in text.lower())
                    logger.info(f"Found {source_count} panic keywords from source '{source}'.")
                    total_panic_count += source_count

            except ImportError:
                logger.error(f"Could not import fetcher module for source: '{source}'")
            except Exception as e:
                logger.error(f"Error occurred while fetching texts from source '{source}': {e}", exc_info=True)

        return total_panic_count

    def analyze(self, **kwargs) -> dict:
        """
        Analyzes the acceleration of panic keywords to detect a market panic event.
        A panic event is signaled if the keyword count in the last 10 minutes
        is 200% higher than in the previous 10 minutes.

        Returns:
            A dictionary with a signal:
            - 'EXTREME_VOLATILITY_WARNING': if a panic spike is detected.
            - 'NORMAL': otherwise.
        """
        logger.debug("Analyzing for panic keyword acceleration...")

        # 1. Get the current panic keyword count and record it with a timestamp
        current_timestamp = time.time()
        keyword_count = self._count_panic_keywords(**kwargs)
        self.panic_history.append((current_timestamp, keyword_count))

        # Make a copy for safe iteration
        history = list(self.panic_history)

        # 2. Define time windows
        ten_minutes_ago = current_timestamp - 600
        twenty_minutes_ago = current_timestamp - 1200

        # 3. Count keywords in the recent and previous 10-minute windows
        recent_window_count = sum(count for ts, count in history if ts > ten_minutes_ago)
        previous_window_count = sum(count for ts, count in history if twenty_minutes_ago < ts <= ten_minutes_ago)

        logger.info(f"Panic keyword count: Recent 10min = {recent_window_count}, Previous 10min = {previous_window_count}")

        # 4. Check for panic acceleration
        signal = "NORMAL"
        # Avoid division by zero and ensure the previous count is meaningful
        if previous_window_count > 0:
            percentage_increase = ((recent_window_count - previous_window_count) / previous_window_count) * 100
            logger.info(f"Panic keyword acceleration: {percentage_increase:.2f}%")

            if percentage_increase >= 200:
                logger.warning(f"PANIC DETECTED! Keyword frequency increased by {percentage_increase:.2f}%.")
                signal = "EXTREME_VOLATILITY_WARNING"
        elif recent_window_count > 5: # If the baseline is zero, a significant absolute number can also trigger
             logger.warning(f"PANIC DETECTED! Sudden appearance of {recent_window_count} keywords from a baseline of zero.")
             signal = "EXTREME_VOLATILITY_WARNING"


        # The primary output is now a state, not a trading signal
        return {
            "status": signal,
            "recent_panic_events": recent_window_count
        }

    # This method is kept for compatibility in case other parts of the system call it,
    # but it will now delegate to the new `analyze` logic.
    def get_fused_sentiment(self, **kwargs) -> dict:
        analysis_result = self.analyze(**kwargs)

        # Translate the new output to the old format to avoid breaking interfaces.
        # This is a transitional measure. The caller should be updated to use `analyze`.
        frenzy_mode = (analysis_result["status"] == "EXTREME_VOLATILITY_WARNING")

        # We no longer generate a buy/sell signal here. This module's job is to warn.
        return {
            "signal": 0, # Neutral signal, as execution logic will now act on the frenzy status
            "fused_score": analysis_result["recent_panic_events"], # The score is now the raw count
            "frenzy_mode_active": frenzy_mode
        }
