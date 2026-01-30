import logging
import time
import pandas as pd
import numpy as np
from pytrends.request import TrendReq
from src.utils.decorators import retry_with_backoff

logger = logging.getLogger(__name__)

class SatelliteAnalyzer:
    """
    The Satellite Sense: Monitors global search interest via Google Trends.
    Acts as a contrarian indicator: Extreme FOMO (High Interest) often marks tops.
    """
    def __init__(self, fetch_interval_seconds: int = 14400, z_score_threshold: float = 2.0):
        self.fetch_interval_seconds = fetch_interval_seconds
        self.z_score_threshold = z_score_threshold
        # tz=360 is US CST (approx), but using 0 (UTC) is often safer. Let's stick to default or 360.
        self.pytrends = TrendReq(hl='en-US', tz=360)
        self.cache = {} # {slug: {'timestamp': 0, 'signal': 0, 'z_score': 0}}

        # Simple mapping for common assets.
        # In a future iteration, this could be moved to config.
        self.keyword_map = {
            'bitcoin': 'Bitcoin',
            'ethereum': 'Ethereum',
            'solana': 'Solana',
            'ripple': 'XRP',
            'binance-coin': 'BNB',
            'cardano': 'Cardano',
            'dogecoin': 'Dogecoin',
            'pepe': 'Pepe',
            'shiba-inu': 'Shiba Inu'
        }

    def _get_keyword(self, slug: str) -> str:
        return self.keyword_map.get(slug, slug.capitalize())

    @retry_with_backoff(retries=2, backoff_in_seconds=60)
    def _fetch_interest(self, keyword: str) -> pd.DataFrame:
        """Fetches interest over time for the last 90 days."""
        try:
            # timeframe='today 3-m' means last 3 months
            self.pytrends.build_payload([keyword], cat=0, timeframe='today 3-m', geo='', gprop='')
            data = self.pytrends.interest_over_time()
            if data.empty:
                logger.warning(f"Google Trends returned empty data for {keyword}.")
                return pd.DataFrame()
            return data
        except Exception as e:
            # pytrends throws various exceptions, including TooManyRequestsError (429)
            logger.error(f"Error fetching Google Trends for {keyword}: {e}")
            raise e

    def get_satellite_signal(self, slug: str) -> float:
        """
        Generates a signal based on search interest Z-score.
        Returns:
            -1.0 (Bearish/FOMO) if Z > threshold (e.g. 2.0)
            -0.5 (Warning) if Z > 1.5
             0.5 (Value) if Z < -1.5
             0.0 (Neutral) otherwise
        """
        now = time.time()
        cached = self.cache.get(slug)

        # Check cache validity
        if cached and (now - cached['timestamp'] < self.fetch_interval_seconds):
            logger.debug(f"Returning cached Satellite signal for {slug}: {cached['signal']}")
            return cached['signal']

        keyword = self._get_keyword(slug)
        logger.info(f"Fetching fresh Satellite data for {slug} (Keyword: {keyword})...")

        try:
            df = self._fetch_interest(keyword)
            if df.empty or keyword not in df.columns:
                logger.warning(f"No valid data for {slug}. Returning Neutral.")
                self.cache[slug] = {'timestamp': now, 'signal': 0.0}
                return 0.0

            series = df[keyword]

            # Ensure we have enough data points
            if len(series) < 10:
                logger.warning(f"Not enough data points for {slug} ({len(series)}). Returning Neutral.")
                self.cache[slug] = {'timestamp': now, 'signal': 0.0}
                return 0.0

            mean = series.mean()
            std = series.std()

            if std == 0:
                z_score = 0
            else:
                current_interest = series.iloc[-1]
                z_score = (current_interest - mean) / std

            logger.info(f"Satellite Stats for {slug}: Current={series.iloc[-1]}, Mean={mean:.2f}, Std={std:.2f}, Z-Score={z_score:.2f}")

            signal = 0.0
            if z_score > self.z_score_threshold:
                logger.info(f"High Search Interest detected for {slug} (Z={z_score:.2f}). FOMO Alert. Signal: -1.0")
                signal = -1.0
            elif z_score > 1.5:
                signal = -0.5
            elif z_score < -1.5:
                logger.info(f"Low Search Interest detected for {slug} (Z={z_score:.2f}). Contrarian Buy. Signal: 0.5")
                signal = 0.5

            # Update Cache
            self.cache[slug] = {
                'timestamp': now,
                'signal': signal,
                'z_score': z_score
            }
            return signal

        except Exception as e:
            logger.error(f"Failed to generate Satellite signal for {slug}: {e}")
            # Return neutral on failure, don't crash
            return 0.0
