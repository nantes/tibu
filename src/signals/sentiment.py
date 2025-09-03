import pandas as pd
import logging
import pickle
import os
from src.config.manager import ConfigManager
from src.database.manager import get_historical_fused_sentiment

logger = logging.getLogger(__name__)
STATE_FILE = "data/sentiment_analyzer.pkl"

class SentimentAnalyzer:
    """
    Analyzes fused sentiment data to detect market frenzies and generate trading signals.
    """
    def __init__(self, db_file: str = None):
        """
        Initializes the SentimentAnalyzer.
        :param db_file: Optional path to a database file for testing purposes.
        """
        logger.debug(f"Executing {__name__}.SentimentAnalyzer.__init__...")
        self.config_manager = ConfigManager()
        self.db_file = db_file or self.config_manager.get_database_path()
        self.weights = self.config_manager.get_sentiment_fusion_weights()
        self.extreme_threshold = self.config_manager.get_extreme_sentiment_threshold()
        self.frenzy_threshold = self.config_manager.get_sentiment_frenzy_threshold()
        self.historical_window_size = self.config_manager.get_sentiment_baseline_window()

        self.historical_fused_scores = pd.Series(dtype=float) # Initialize as empty series
        self.baseline_mean = 0.0
        self.baseline_std = 0.0

        if not self.load_state():
            self.recalculate_baseline()
        logger.debug(f"{__name__}.SentimentAnalyzer.__init__ completed.")

    def save_state(self):
        """Saves the analyzer's state to a file."""
        logger.debug(f"Executing {__name__}.save_state...")
        try:
            with open(STATE_FILE, 'wb') as f:
                state = {
                    'historical_fused_scores': self.historical_fused_scores,
                    'baseline_mean': self.baseline_mean,
                    'baseline_std': self.baseline_std
                }
                pickle.dump(state, f)
            logger.info(f"SentimentAnalyzer state saved to {STATE_FILE}")
        except Exception as e:
            logger.error(f"Fallo en {__name__} al guardar el estado: {e}", exc_info=True)
        logger.debug(f"{__name__}.save_state completed.")

    def load_state(self) -> bool:
        """
        Loads the analyzer's state from a file. If the file is corrupt, it is deleted
        and the analyzer starts with a virgin state.
        Returns True if successful, False otherwise.
        """
        logger.debug(f"Executing {__name__}.load_state...")
        if not os.path.exists(STATE_FILE):
            logger.info(f"SentimentAnalyzer state file not found at {STATE_FILE}. Will calculate from scratch.")
            logger.debug(f"{__name__}.load_state completed, file not found.")
            return False
        try:
            with open(STATE_FILE, 'rb') as f:
                state = pickle.load(f)
                self.historical_fused_scores = state['historical_fused_scores']
                self.baseline_mean = state['baseline_mean']
                self.baseline_std = state['baseline_std']
            logger.info(f"SentimentAnalyzer state successfully loaded from {STATE_FILE}")
            logger.debug(f"{__name__}.load_state completed successfully.")
            return True
        except Exception as e:
            logger.critical(f"CRITICAL: Failed to load state from {STATE_FILE} due to corruption or error. Deleting corrupt file and starting with a virgin state. Error: {e}", exc_info=True)
            try:
                os.remove(STATE_FILE)
                logger.info(f"Successfully deleted corrupt state file: {STATE_FILE}")
            except OSError as ose:
                logger.error(f"Could not delete corrupt state file {STATE_FILE}: {ose}", exc_info=True)

            # Reset to virgin state
            self.historical_fused_scores = pd.Series(dtype=float)
            self.baseline_mean = 0.0
            self.baseline_std = 0.0
            logger.debug(f"{__name__}.load_state completed after error.")
            return False

    def recalculate_baseline(self):
        """
        Recalculates the baseline mean and std from the latest historical fused sentiment scores.
        This should be called periodically to keep the baseline fresh.
        """
        logger.debug(f"Executing {__name__}.recalculate_baseline...")
        logger.info("Recalculating sentiment baseline...")
        self.historical_fused_scores = get_historical_fused_sentiment(db_file=self.db_file)

        if not self.historical_fused_scores.empty and len(self.historical_fused_scores) >= self.historical_window_size:
            self.baseline_mean = self.historical_fused_scores.rolling(window=self.historical_window_size, min_periods=self.historical_window_size).mean().iloc[-1]
            self.baseline_std = self.historical_fused_scores.rolling(window=self.historical_window_size, min_periods=self.historical_window_size).std().iloc[-1]
            logger.info(f"New Baseline Mean: {self.baseline_mean:.4f}, New Baseline Std: {self.baseline_std:.4f}")
        else:
            self.baseline_mean = 0
            self.baseline_std = 0
            logger.warning(f"Not enough historical data ({len(self.historical_fused_scores)} records) to calculate baseline with window {self.historical_window_size}.")
        logger.debug(f"{__name__}.recalculate_baseline completed.")


    def analyze_sentiment(self, news_score: float, social_score: float) -> dict:
        """
        Analyzes the current sentiment by fusing news and generic social media scores,
        detects frenzies, and generates a trading signal.

        :param news_score: The sentiment score from news headlines.
        :param social_score: The sentiment score from a social media source (e.g., Stocktwits).
        :return: A dictionary containing the signal, fused_score, and frenzy_mode_active status.
        """
        logger.debug(f"Executing {__name__}.analyze_sentiment...")
        news_score = news_score or 0.0
        social_score = social_score or 0.0

        # Get weights from config, with defaults as per the directive
        news_weight = self.weights.get('news', 0.3)
        social_weight = self.weights.get('social', 0.7)

        # Fusion calculation
        fused_score = (news_score * news_weight) + (social_score * social_weight)

        # Frenzy mode detection
        frenzy_mode_active = False
        if self.baseline_std > 0:  # Avoid division by zero or spurious signals
            deviation = abs(fused_score - self.baseline_mean)
            if deviation > (self.frenzy_threshold * self.baseline_std):
                frenzy_mode_active = True

        # Contrarian signal generation
        signal = 0
        if fused_score <= -self.extreme_threshold:
            signal = 1  # BUY
        elif fused_score >= self.extreme_threshold:
            signal = -1  # SELL

        logger.debug("--- Sentiment Fusion Analysis ---")
        logger.debug(f"  News Score:      {news_score:.4f} (Weight: {news_weight})")
        logger.debug(f"  Social Score:    {social_score:.4f} (Weight: {social_weight})")
        logger.debug(f"  Fused Score:     {fused_score:.4f}")
        logger.debug(f"  Baseline Mean:   {self.baseline_mean:.4f}")
        logger.debug(f"  Baseline Std Dev:{self.baseline_std:.4f}")
        logger.debug(f"  Frenzy Mode:     {'ACTIVE' if frenzy_mode_active else 'INACTIVE'}")
        logger.debug(f"  Contrarian Threshold: +/- {self.extreme_threshold}")
        logger.debug(f"  Signal:          {signal}")
        logger.debug("---------------------------------")

        result = {
            "signal": signal,
            "fused_score": fused_score,
            "frenzy_mode_active": frenzy_mode_active
        }
        logger.debug(f"{__name__}.analyze_sentiment completed. Result: {result}")
        return result
