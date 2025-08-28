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
        self.signal_keys = ['technical_signal', 'sentiment_signal', 'derivatives_signal', 'onchain_signal', 'volatility_value']
        self.historical_signatures_df = pd.DataFrame()
        self.index = None
        self.prime_cache()
        logger.debug(f"{__name__}.EchoAnalyzer.__init__ completed.")

    def prime_cache(self):
        """Loads historical trade signatures and builds the FAISS index."""
        logger.debug(f"Executing {__name__}.prime_cache...")
        logger.info("EchoAnalyzer: Priming historical trade signature cache...")
        try:
            with sqlite3.connect(self.db_file) as conn:
                self.historical_signatures_df = pd.read_sql_query("SELECT * FROM trade_signatures", conn)

            if not self.historical_signatures_df.empty:
                vectors = np.ascontiguousarray(self.historical_signatures_df[self.signal_keys].values.astype('float32'))
                faiss.normalize_L2(vectors)  # Normalize vectors for cosine similarity
                d = vectors.shape[1]
                self.index = faiss.IndexFlatIP(d)  # Use Inner Product index for cosine similarity
                self.index.add(vectors)
                logger.info(f"EchoAnalyzer: Cache primed with {len(self.historical_signatures_df)} signatures and FAISS index built (IP).")
            else:
                logger.info("EchoAnalyzer: No historical signatures found to build index.")
                self.index = None

        except (sqlite3.Error, pd.io.sql.DatabaseError) as e:
            logger.error(f"Fallo en {__name__} al preparar el caché desde la base de datos: {e}", exc_info=True)
            self.historical_signatures_df = pd.DataFrame()
            self.index = None
        logger.debug(f"{__name__}.prime_cache completed.")

    def refresh_cache(self):
        """Public method to refresh the cache."""
        logger.debug(f"Executing {__name__}.refresh_cache...")
        self.prime_cache()
        logger.debug(f"{__name__}.refresh_cache completed.")

    def generate_signal(self, current_signals: dict, k: int = 10) -> int:
        """
        Generates an echo signal by comparing current market signals to historical ones using FAISS.

        :param current_signals: A dictionary of the current signals.
        :param k: The number of nearest neighbors to search for.
        :return: 1 for a bullish echo, -1 for a bearish echo, 0 for no significant echo.
        """
        logger.debug(f"Executing {__name__}.generate_signal...")
        if self.historical_signatures_df.empty or self.index is None:
            logger.debug("No historical signatures or FAISS index available. No echo signal.")
            logger.debug(f"{__name__}.generate_signal completed. Result: 0")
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
        logger.debug(f"Current normalized signal vector for echo analysis: {current_vector}")

        # FAISS search with IndexFlatIP. For normalized vectors, IP is cosine similarity.
        # The 'distances' returned are the actual cosine similarity scores.
        scores, indices = self.index.search(current_vector, k)

        strong_echoes = []
        # The returned scores are the cosine similarities. Higher is better.
        for i, score in enumerate(scores[0]):
            if score >= self.similarity_threshold:
                idx = indices[0][i]
                outcome = self.historical_signatures_df.loc[idx, 'outcome']
                if outcome == 'WIN':
                    strong_echoes.append(1)
                elif outcome == 'LOSS':
                    strong_echoes.append(-1)

        if not strong_echoes:
            logger.debug(f"{__name__}.generate_signal completed. No strong echoes found. Result: 0")
            return 0

        final_signal = np.sign(sum(strong_echoes))

        if final_signal != 0:
            logger.info(f"EchoSense Signal: {final_signal}. Found {len(strong_echoes)} similar past trades ({strong_echoes.count(1)} WINs, {strong_echoes.count(-1)} LOSSes).")

        logger.debug(f"{__name__}.generate_signal completed. Result: {int(final_signal)}")
        return int(final_signal)
