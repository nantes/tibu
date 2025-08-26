import pandas as pd
from src.config.manager import ConfigManager
from src.database.manager import get_historical_fused_sentiment

class SentimentAnalyzer:
    """
    Analyzes fused sentiment data to detect market frenzies and generate trading signals.
    """
    def __init__(self):
        """
        Initializes the SentimentAnalyzer.
        """
        self.config_manager = ConfigManager()
        self.weights = self.config_manager.get_sentiment_fusion_weights()
        self.extreme_threshold = self.config_manager.get_extreme_sentiment_threshold()
        self.frenzy_threshold = self.config_manager.get_sentiment_frenzy_threshold()
        self.historical_window_size = self.config_manager.get_sentiment_baseline_window()

        self.historical_fused_scores = pd.Series(dtype=float) # Initialize as empty series
        self.baseline_mean = 0
        self.baseline_std = 0

        self.recalculate_baseline()

    def recalculate_baseline(self):
        """
        Recalculates the baseline mean and std from the latest historical fused sentiment scores.
        This should be called periodically to keep the baseline fresh.
        """
        print("Recalculating sentiment baseline...")
        self.historical_fused_scores = get_historical_fused_sentiment()

        if not self.historical_fused_scores.empty and len(self.historical_fused_scores) >= self.historical_window_size:
            self.baseline_mean = self.historical_fused_scores.rolling(window=self.historical_window_size, min_periods=self.historical_window_size).mean().iloc[-1]
            self.baseline_std = self.historical_fused_scores.rolling(window=self.historical_window_size, min_periods=self.historical_window_size).std().iloc[-1]
            print(f"New Baseline Mean: {self.baseline_mean:.4f}, New Baseline Std: {self.baseline_std:.4f}")
        else:
            self.baseline_mean = 0
            self.baseline_std = 0
            print(f"Warning: Not enough historical data ({len(self.historical_fused_scores)} records) to calculate baseline with window {self.historical_window_size}.")


    def analyze_sentiment(self, metrics: dict, vader_score: float = 0.0) -> dict:
        """
        Analyzes the current sentiment, detects frenzies, and generates a signal.

        :param metrics: A dictionary with the 'sentiment_balance'.
        :param vader_score: The sentiment score from VADER analysis.
        :return: A dictionary containing the signal, fused_score, and frenzy_mode_active status.
        """
        santiment_score = metrics.get('sentiment_balance') or 0.0
        vader_score = vader_score or 0.0

        # Fusion calculation
        fused_score = (santiment_score * self.weights.get('santiment', 0.5)) + \
                      (vader_score * self.weights.get('vader', 0.5))

        # Frenzy mode detection
        frenzy_mode_active = False
        if self.baseline_std > 0: # Avoid division by zero or spurious signals
            deviation = abs(fused_score - self.baseline_mean)
            if deviation > (self.frenzy_threshold * self.baseline_std):
                frenzy_mode_active = True

        # Contrarian signal generation
        signal = 0
        if fused_score <= -self.extreme_threshold:
            signal = 1  # BUY
        elif fused_score >= self.extreme_threshold:
            signal = -1 # SELL

        print("--- Sentiment Fusion Analysis ---")
        print(f"  Santiment Score: {santiment_score:.4f} (Weight: {self.weights.get('santiment', 0.5)})")
        print(f"  VADER Score:     {vader_score:.4f} (Weight: {self.weights.get('vader', 0.5)})")
        print(f"  Fused Score:     {fused_score:.4f}")
        print(f"  Baseline Mean:   {self.baseline_mean:.4f}")
        print(f"  Baseline Std Dev:{self.baseline_std:.4f}")
        print(f"  Frenzy Mode:     {'ACTIVE' if frenzy_mode_active else 'INACTIVE'}")
        print(f"  Contrarian Threshold: +/- {self.extreme_threshold}")
        print(f"  Signal:          {signal}")
        print("---------------------------------")

        return {
            "signal": signal,
            "fused_score": fused_score,
            "frenzy_mode_active": frenzy_mode_active
        }
