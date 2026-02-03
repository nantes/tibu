import importlib
import logging
import os
import pickle
from collections import deque

import pandas as pd

from src.config.manager import ConfigManager
from src.database.manager import get_historical_fused_sentiment

STATE_FILE = "data/sentiment_analyzer.pkl"
logger = logging.getLogger(__name__)

class SentimentAnalyzer:
    """
    Analyzes market sentiment by dynamically fusing multiple configurable sources,
    comparing the result to a dynamic baseline, and activating a "frenzy mode"
    during extreme deviations.
    """

    def __init__(self, db_file: str = None, llm_analyzer=None):
        logger.debug("Initializing new modular SentimentAnalyzer...")
        self.config_manager = ConfigManager()
        self.db_file = db_file or self.config_manager.get_database_path()
        self.llm_analyzer = llm_analyzer

        # Load the entire sentiment configuration block
        sentiment_config = self.config_manager.get_sentiment_config()
        self.sources = sentiment_config.get('sources', [])
        self.weights = sentiment_config.get('weights', {})
        self.frenzy_threshold = sentiment_config.get('frenzy_threshold', 2.5)
        self.extreme_threshold = sentiment_config.get('extreme_threshold', 0.5)
        self.baseline_window = sentiment_config.get('baseline_window', 200)
        self.llm_sentiment_enabled = sentiment_config.get('llm_sentiment_enabled', False)
        self.news_fetch_interval = sentiment_config.get('news_fetch_interval_seconds', 900)
        self.source_configs = {source: sentiment_config.get(source, {}) for source in self.sources}

        # State to be persisted
        self.historical_fused_scores = deque(maxlen=self.baseline_window)
        self.baseline_mean = 0.0
        self.baseline_std = 1.0  # Default to 1 to avoid division by zero
        self.last_breakdown = {} # Stores the latest detailed scores per source

        if not self.load_state():
            self.recalculate_baseline()
        logger.debug("Modular SentimentAnalyzer initialized.")

    def save_state(self):
        """Saves the analyzer's state to a file."""
        logger.debug("Saving SentimentAnalyzer state...")
        try:
            # Asegurar que el directorio data/ existe antes de guardar
            os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
            with open(STATE_FILE, 'wb') as f:
                state = {
                    'historical_fused_scores': list(self.historical_fused_scores),
                    'baseline_mean': self.baseline_mean,
                    'baseline_std': self.baseline_std
                }
                pickle.dump(state, f)
            logger.info(f"SentimentAnalyzer state saved to {STATE_FILE}")
        except Exception as e:
            logger.error(f"Failed to save SentimentAnalyzer state: {e}", exc_info=True)

    def load_state(self) -> bool:
        """Loads the analyzer's state from a file."""
        logger.debug("Loading SentimentAnalyzer state...")
        if not os.path.exists(STATE_FILE):
            logger.info(f"State file not found at {STATE_FILE}. Will build baseline from scratch.")
            return False
        try:
            with open(STATE_FILE, 'rb') as f:
                state = pickle.load(f)
            self.historical_fused_scores = deque(state['historical_fused_scores'], maxlen=self.baseline_window)
            self.baseline_mean = state['baseline_mean']
            self.baseline_std = state.get('baseline_std', 1.0) # aget for backwards compatibility
            if self.baseline_std == 0: self.baseline_std = 1.0 # Ensure not zero
            logger.info("SentimentAnalyzer state loaded successfully.")
            return True
        except Exception as e:
            logger.critical(f"Failed to load state from {STATE_FILE}, deleting corrupt file. Error: {e}", exc_info=True)
            os.remove(STATE_FILE)
            return False

    def recalculate_baseline(self):
        """(Re)calculates the historical baseline for sentiment from the database."""
        logger.info("Recalculating sentiment baseline from database...")
        historical_data = get_historical_fused_sentiment(db_file=self.db_file)
        if historical_data.empty or len(historical_data) < 2:
            logger.warning("Not enough historical sentiment data to build baseline.")
            return

        self.historical_fused_scores.extend(historical_data.tail(self.baseline_window))
        if len(self.historical_fused_scores) > 1:
            series = pd.Series(list(self.historical_fused_scores))
            self.baseline_mean = series.mean()
            self.baseline_std = series.std()
            if pd.isna(self.baseline_std) or self.baseline_std == 0:
                self.baseline_std = 1.0
        logger.info(f"Sentiment baseline recalculated. Mean: {self.baseline_mean:.4f}, Std Dev: {self.baseline_std:.4f}")

    def _fuse_scores(self, scores: dict) -> float:
        """
        Fusiona las puntuaciones de múltiples fuentes utilizando una media ponderada.
        """
        if not scores:
            logger.warning("No se recibieron puntuaciones de sentimiento para fusionar.")
            return 0.0

        weighted_scores = 0
        total_weight = 0

        # Recupera los pesos de la configuración.
        fusion_weights = self.config_manager.get_sentiment_fusion_weights()

        for source, score in scores.items():
            weight = fusion_weights.get(source, 0)
            if weight > 0:
                weighted_scores += score * weight
                total_weight += weight
            else:
                logger.debug(f"La fuente de sentimiento '{source}' no tiene un peso definido o es cero, será ignorada.")

        if total_weight == 0:
            logger.warning("Ninguna de las fuentes de sentimiento recibidas tenía un peso de fusión válido. Resultando en una puntuación neutral.")
            return 0.0

        fused_score = weighted_scores / total_weight
        logger.info(f"Puntuación de sentimiento fusionada (ponderada): {fused_score:.4f}")
        return fused_score

    def get_fused_sentiment(self, **kwargs) -> dict:
        """
        Dynamically fetches sentiment from all configured sources, fuses them,
        and generates a trading signal.

        Args:
            **kwargs: Asset-specific identifiers like asset_slug, asset_cashtag, etc.

        Returns:
            A dictionary containing the signal, fused_score, and frenzy_mode_active status.
        """
        logger.debug("Getting fused sentiment from modular sources...")

        # 1. Fetch scores from all active sources
        scores = {}
        logger.info(f"Sentiment sources to be activated: {self.sources}")
        for source in self.sources:
            logger.debug(f"Activating sentiment source: '{source}'")
            try:

                # Resolve module path based on source
                if source == 'santiment':
                    module_path = f'src.data.{source}_fetcher'
                else:
                    module_path = f'src.sentiment.fetchers.{source}_fetcher'
                
                fetcher_module = importlib.import_module(module_path)

                # Prepare arguments for the specific fetcher
                fetcher_args = {}
                source_config = self.source_configs.get(source, {})
                if source == 'newsapi':
                    query_template = source_config.get('query', "{asset_slug}")
                    # Fix KeyError: Ensure asset_slug is passed to format
                    fetcher_args['query'] = query_template.format(
                        asset_slug=kwargs.get('asset_slug'), 
                        asset_name=kwargs.get('asset_slug'), 
                        asset_cashtag=kwargs.get('asset_cashtag')
                    )
                    fetcher_args['fetch_interval'] = self.news_fetch_interval
                elif source == 'stocktwits':
                    fetcher_args['asset_symbol'] = kwargs.get('stocktwits_symbol')
                    fetcher_args['limit'] = source_config.get('limit', 30)
                elif source == 'cryptopanic':
                    # Extract base symbol from stocktwits_symbol (e.g. BTC.X -> BTC)
                    # or from asset_cashtag (e.g. $BTC -> BTC)
                    symbol = kwargs.get('stocktwits_symbol', 'BTC').split('.')[0]
                    if not symbol or symbol == 'None':
                         symbol = kwargs.get('asset_cashtag', '$BTC').replace('$', '')
                    
                    fetcher_args['currency'] = symbol
                    fetcher_args['filter_type'] = source_config.get('filter', 'hot')
                elif source == 'coingecko':
                    fetcher_args['asset_id'] = kwargs.get('asset_slug', 'bitcoin')

                result = fetcher_module.get_sentiment_score(**fetcher_args)

                if result is not None:
                    if isinstance(result, dict):
                        score = result.get('score', 0.0)
                        headlines = result.get('headlines', [])

                        # Apply LLM analysis if enabled and headlines are present
                        if source == 'newsapi' and self.llm_sentiment_enabled and self.llm_analyzer and headlines:
                            logger.info(f"Applying LLM refinement to NewsAPI sentiment...")
                            llm_result = self.llm_analyzer.analyze_sentiment(kwargs.get('asset_slug'), headlines)
                            llm_score = llm_result.get('score', score)
                            logger.info(f"LLM sentiment score: {llm_score:.4f} (Original: {score:.4f})")
                            score = llm_score

                        scores[source] = score
                    else:
                        scores[source] = result

                    logger.info(f"Received score from '{source}': {scores[source]:.4f}")
            except ImportError:
                logger.error(f"Could not import fetcher module for source: '{source}'")
            except Exception as e:
                logger.error(f"Error occurred while fetching sentiment from source '{source}': {e}", exc_info=True)

        if not scores:
            logger.warning("No sentiment scores could be fetched from any source.")
            self.last_breakdown = {}
            return {"signal": 0, "fused_score": 0.0, "frenzy_mode_active": False}

        # Store for observability
        self.last_breakdown = scores

        # 2. Fuse the scores using the new weighted method
        fused_score = self._fuse_scores(scores)

        # 3. Frenzy mode detection
        deviation = abs(fused_score - self.baseline_mean)
        frenzy_mode_active = deviation > (self.frenzy_threshold * self.baseline_std)
        if frenzy_mode_active:
            logger.info(f"Sentiment frenzy mode ACTIVE. Deviation {deviation:.4f} > Threshold {self.frenzy_threshold * self.baseline_std:.4f}")

        # 4. Contrarian signal generation
        signal = 0
        if fused_score >= self.extreme_threshold:
            signal = -1  # Extreme Greed -> SELL
        elif fused_score <= -self.extreme_threshold:
            signal = 1  # Extreme Fear -> BUY

        # 5. Update historical data for next cycle's baseline
        self.historical_fused_scores.append(fused_score)

        return {
            "signal": signal,
            "fused_score": fused_score,
            "frenzy_mode_active": frenzy_mode_active
        }
