import pandas as pd
from collections import deque
import pickle
import os
import logging
from typing import List, Dict

from src.config.manager import ConfigManager
from src.database.manager import get_historical_fused_sentiment
from src.sentiment.news_analyzer import get_vader_sentiment_score

STATE_FILE = "data/sentiment_analyzer_state.pkl"
logger = logging.getLogger(__name__)

class SentimentAnalyzer:
    """
    Analyzes market sentiment by fusing multiple sources (news and Twitter)
    and comparing the result to a dynamic baseline, activating a "frenzy mode"
    during extreme deviations.
    """
    def __init__(self):
        logger.debug(f"Executing {__name__}.SentimentAnalyzer.__init__...")
        config = ConfigManager()
        self.baseline_window = config.get_sentiment_baseline_window()
        self.frenzy_threshold = config.config.get('sentiment_frenzy_threshold', 2.5)
        # Weights for the new hypersonic sentiment fusion
        self.twitter_weight = 0.7
        self.news_weight = 0.3

        # The state to be persisted
        self.historical_sentiment = deque(maxlen=self.baseline_window)
        self.mean = 0
        self.std_dev = 1

        # Attempt to load saved state, otherwise build baseline from scratch
        if not self.load_state():
            self.recalculate_baseline()
        logger.debug(f"{__name__}.SentimentAnalyzer.__init__ completed.")

    def save_state(self):
        """Saves the analyzer's state to a file."""
        logger.debug(f"Executing {__name__}.save_state...")
        state = {
            'historical_sentiment': list(self.historical_sentiment),
            'mean': self.mean,
            'std_dev': self.std_dev
        }
        try:
            with open(STATE_FILE, 'wb') as f:
                pickle.dump(state, f)
            logger.info("SentimentAnalyzer state saved.")
        except IOError as e:
            logger.error(f"Fallo en {__name__} al guardar el estado: {e}")
        logger.debug(f"{__name__}.save_state completed.")

    def load_state(self) -> bool:
        """Loads the analyzer's state from a file."""
        logger.debug(f"Executing {__name__}.load_state...")
        if os.path.exists(STATE_FILE):
            try:
                with open(STATE_FILE, 'rb') as f:
                    state = pickle.load(f)
                self.historical_sentiment = deque(state['historical_sentiment'], maxlen=self.baseline_window)
                self.mean = state['mean']
                self.std_dev = state['std_dev']
                logger.info("SentimentAnalyzer state loaded from file.")
                logger.debug(f"{__name__}.load_state completed successfully.")
                return True
            except (IOError, pickle.UnpicklingError, KeyError) as e:
                logger.error(f"Fallo en {__name__} al cargar el estado, se recalculará la línea de base. Error: {e}")
                os.remove(STATE_FILE) # Remove corrupted file
                logger.debug(f"{__name__}.load_state completed with failure.")
                return False
        logger.debug(f"{__name__}.load_state completed, file not found.")
        return False

    def recalculate_baseline(self):
        """
        (Re)calculates the historical baseline for sentiment from the database.
        """
        logger.debug(f"Executing {__name__}.recalculate_baseline...")
        logger.info("Recalculating sentiment baseline from database...")
        historical_data = get_historical_fused_sentiment()
        if historical_data.empty:
            logger.warning("No historical sentiment data found to build baseline.")
            logger.debug(f"{__name__}.recalculate_baseline completed early, no data.")
            return

        if len(historical_data) > self.baseline_window:
            recent_data = historical_data.tail(self.baseline_window)
        else:
            recent_data = historical_data

        self.historical_sentiment.extend(recent_data)

        if self.historical_sentiment:
            self.mean = pd.Series(self.historical_sentiment).mean()
            self.std_dev = pd.Series(self.historical_sentiment).std()
            if self.std_dev == 0 or pd.isna(self.std_dev):
                self.std_dev = 1
        logger.info(f"Sentiment baseline recalculated. Mean: {self.mean:.4f}, Std Dev: {self.std_dev:.4f}")
        logger.debug(f"{__name__}.recalculate_baseline completed.")

    def analyze_sentiment(self, news_headlines: List[str], tweet_texts: List[str]) -> Dict:
        """
        Analyzes the latest sentiment data by fusing news and Twitter sentiment,
        then comparing it against the historical baseline.

        Args:
            news_headlines (List[str]): A list of news headlines.
            tweet_texts (List[str]): A list of recent tweet texts.

        Returns:
            A dictionary containing the sentiment signal and frenzy mode status.
        """
        logger.debug(f"Executing {__name__}.analyze_sentiment...")

        # 1. Calculate sentiment scores for each source
        news_score = get_vader_sentiment_score(news_headlines)
        twitter_score = get_vader_sentiment_score(tweet_texts)
        logger.info(f"Raw sentiment scores -> News: {news_score:.4f}, Twitter: {twitter_score:.4f}")

        # 2. Fuse the scores using the defined weights
        fused_score = (twitter_score * self.twitter_weight) + (news_score * self.news_weight)
        logger.info(f"Hypersonic fused sentiment score: {fused_score:.4f}")

        # 3. Calculate Z-score against the historical baseline
        if self.std_dev != 0:
            z_score = (fused_score - self.mean) / self.std_dev
        else:
            z_score = 0
        logger.debug(f"Z-score: {z_score:.4f}")

        # 4. Determine frenzy mode
        frenzy_mode_active = abs(z_score) > self.frenzy_threshold
        if frenzy_mode_active:
            logger.info(f"Sentiment frenzy mode activated. Z-score {z_score:.4f} exceeds threshold {self.frenzy_threshold}")

        # 5. Normalize the z_score to a -1 to 1 signal
        signal = max(-1, min(1, z_score))

        # 6. Update historical data with the new fused score for the next cycle's baseline
        self.historical_sentiment.append(fused_score)

        result = {
            "signal": signal,
            "frenzy_mode_active": frenzy_mode_active,
            "z_score": z_score,
            "fused_score": fused_score
        }
        logger.debug(f"{__name__}.analyze_sentiment completed. Result: {result}")
        return result
