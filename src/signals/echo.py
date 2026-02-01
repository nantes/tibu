import sqlite3
import pandas as pd
import numpy as np
import logging
import faiss
from src.database.manager import DB_FILE

logger = logging.getLogger(__name__)

class EchoAnalyzer:
    """
    Analyzes historical trade signatures to find echoes in the current market context.
    This is the first "internal sense" of the TIBURON-01 system.
    """
    def __init__(self, similarity_threshold: float, db_file: str = None):
        """
        Initializes the EchoAnalyzer.

        :param similarity_threshold: The cosine similarity score above which a historical
                                     trade is considered a strong "echo".
        :param db_file: Optional path to the database file. If None, uses the default.
        """
        logger.debug(f"Executing {__name__}.EchoAnalyzer.__init__...")
        if not 0 < similarity_threshold <= 1.0:
            raise ValueError("Similarity threshold must be between 0 and 1.")
        self.similarity_threshold = similarity_threshold
        self.db_file = db_file or DB_FILE
        # Define the order of signals to ensure consistency
        self.signal_keys = ['technical_signal', 'sentiment_signal', 'derivatives_signal', 'onchain_signal', 'volatility_value', 'whale_alert_signal']

        self.historical_signatures_df = pd.DataFrame()
        self.index = None

        # Context-Aware partitions
        self.regime_dfs = {}
        self.regime_indexes = {}

        self.prime_cache()
        logger.debug(f"{__name__}.EchoAnalyzer.__init__ completed.")

    def prime_cache(self):
        """Loads historical trade signatures and builds the FAISS indexes (Global + Per-Regime)."""
        logger.debug(f"Executing {__name__}.prime_cache...")
        logger.info("EchoAnalyzer: Priming historical trade signature cache...")

        self.regime_dfs = {}
        self.regime_indexes = {}

        try:
            with sqlite3.connect(self.db_file) as conn:
                # JOIN with trade_log to get market_regime
                # If trade_log entry is missing, it will be excluded (INNER JOIN), which is safer.
                query = """
                SELECT ts.*, tl.market_regime
                FROM trade_signatures ts
                JOIN trade_log tl ON ts.trade_id = tl.trade_id
                """
                self.historical_signatures_df = pd.read_sql_query(query, conn)

                # Fallback for existing tests or data if JOIN returns nothing but trade_signatures exists (orphaned signatures)
                # But strict consistency suggests we should only use fully linked data.
                if self.historical_signatures_df.empty:
                    # Attempt to load without join just in case, for legacy support or empty trade_log
                    logger.warning("EchoAnalyzer: Join with trade_log returned empty. Attempting legacy load...")
                    self.historical_signatures_df = pd.read_sql_query("SELECT * FROM trade_signatures", conn)
                    if 'market_regime' not in self.historical_signatures_df.columns:
                        self.historical_signatures_df['market_regime'] = 'Unknown'

            if not self.historical_signatures_df.empty:
                # 1. Build Global Index
                self._build_index(self.historical_signatures_df, is_global=True)

                # 2. Build Per-Regime Indexes
                regimes = self.historical_signatures_df['market_regime'].unique()
                for regime in regimes:
                    if regime and regime != 'Unknown':
                        regime_df = self.historical_signatures_df[self.historical_signatures_df['market_regime'] == regime].reset_index(drop=True)
                        if not regime_df.empty:
                            self.regime_dfs[regime] = regime_df
                            self.regime_indexes[regime] = self._create_faiss_index(regime_df)
                            logger.info(f"EchoAnalyzer: Built index for regime '{regime}' with {len(regime_df)} signatures.")
            else:
                logger.info("EchoAnalyzer: No historical signatures found to build index.")
                self.index = None

        except (sqlite3.Error, pd.io.sql.DatabaseError) as e:
            logger.error(f"Fallo en {__name__} al preparar el caché desde la base de datos: {e}", exc_info=True)
            self.historical_signatures_df = pd.DataFrame()
            self.index = None
        logger.debug(f"{__name__}.prime_cache completed.")

    def _create_faiss_index(self, df: pd.DataFrame):
        """Helper to create a FAISS index from a DataFrame."""
        vectors = np.ascontiguousarray(df[self.signal_keys].values.astype('float32'))
        faiss.normalize_L2(vectors)
        d = vectors.shape[1]
        index = faiss.IndexFlatIP(d)
        index.add(vectors)
        return index

    def _build_index(self, df: pd.DataFrame, is_global: bool = False):
        """Builds and stores the index."""
        index = self._create_faiss_index(df)
        if is_global:
            self.index = index
            logger.info(f"EchoAnalyzer: Global cache primed with {len(df)} signatures.")
        return index

    def refresh_cache(self):
        """Public method to refresh the cache."""
        logger.debug(f"Executing {__name__}.refresh_cache...")
        self.prime_cache()
        logger.debug(f"{__name__}.refresh_cache completed.")

    def generate_signal(self, current_signals: dict, k: int = 10, regime: str = None) -> int:
        """
        Generates an echo signal by comparing current market signals to historical ones using FAISS.

        :param current_signals: A dictionary of the current signals.
        :param k: The number of nearest neighbors to search for.
        :param regime: The current market regime (e.g., 'Uptrend'). If provided, filters memory by regime.
        :return: 1 for a bullish echo, -1 for a bearish echo, 0 for no significant echo.
        """
        logger.debug(f"Executing {__name__}.generate_signal with regime={regime}...")

        target_index = None
        target_df = None

        # 1. Select Index based on Regime
        if regime and regime in self.regime_indexes:
            target_index = self.regime_indexes[regime]
            target_df = self.regime_dfs[regime]
            logger.debug(f"EchoAnalyzer: Using Context-Aware Index for '{regime}'.")
        else:
            if regime:
                logger.debug(f"EchoAnalyzer: Regime '{regime}' not found in memory. Falling back to Global Index.")
            target_index = self.index
            target_df = self.historical_signatures_df

        if target_df is None or target_df.empty or target_index is None:
            logger.debug("No historical signatures or FAISS index available. No echo signal.")
            return 0

        vec_list = []
        for key in self.signal_keys:
            signal_name = key.replace('_signal', '').replace('_value', '')
            signal_value = current_signals.get(signal_name)

            if signal_name == 'sentiment' and isinstance(signal_value, dict):
                vec_list.append(signal_value.get('signal', 0))
            else:
                vec_list.append(signal_value)

        current_vector = np.ascontiguousarray(np.array(vec_list, dtype='float32').reshape(1, -1))
        faiss.normalize_L2(current_vector)  # Normalize the query vector

        # Limit k if fewer samples exist
        search_k = min(k, len(target_df))

        # FAISS search
        scores, indices = target_index.search(current_vector, search_k)

        strong_echoes = []
        for i, score in enumerate(scores[0]):
            if score >= self.similarity_threshold:
                idx = indices[0][i]
                # Map FAISS index back to DataFrame row
                # Since we reset_index(drop=True) for sub-dfs, idx corresponds directly to iloc
                outcome = target_df.iloc[idx]['outcome']
                if outcome == 'WIN':
                    strong_echoes.append(1)
                elif outcome == 'LOSS':
                    strong_echoes.append(-1)

        if not strong_echoes:
            logger.debug(f"{__name__}.generate_signal completed. No strong echoes found. Result: 0")
            return 0

        final_signal = np.sign(sum(strong_echoes))

        if final_signal != 0:
            context_str = f"Regime: {regime}" if regime in self.regime_indexes else "Global"
            logger.info(f"EchoSense ({context_str}): Signal {final_signal}. Found {len(strong_echoes)} similar trades ({strong_echoes.count(1)} W, {strong_echoes.count(-1)} L).")

        return int(final_signal)
