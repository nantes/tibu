import sqlite3
import pandas as pd
import numpy as np
import logging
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
        self.prime_cache()
        logger.debug(f"{__name__}.EchoAnalyzer.__init__ completed.")

    def prime_cache(self):
        """Loads all historical trade signatures from the database into memory."""
        logger.debug(f"Executing {__name__}.prime_cache...")
        logger.info("EchoAnalyzer: Priming historical trade signature cache...")
        try:
            with sqlite3.connect(self.db_file) as conn:
                self.historical_signatures_df = pd.read_sql_query("SELECT * FROM trade_signatures", conn)
            logger.info(f"EchoAnalyzer: Cache primed with {len(self.historical_signatures_df)} signatures.")
        except (sqlite3.Error, pd.io.sql.DatabaseError) as e:
            logger.error(f"Fallo en {__name__} al preparar el caché desde la base de datos: {e}", exc_info=True)
            self.historical_signatures_df = pd.DataFrame()
        logger.debug(f"{__name__}.prime_cache completed.")

    def refresh_cache(self):
        """Public method to refresh the cache."""
        logger.debug(f"Executing {__name__}.refresh_cache...")
        self.prime_cache()
        logger.debug(f"{__name__}.refresh_cache completed.")

    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculates the cosine similarity between two vectors."""
        # This is a low-level math function, debug logging here would be too noisy.
        vec1 = np.nan_to_num(vec1.astype(float))
        vec2 = np.nan_to_num(vec2.astype(float))

        dot_product = np.dot(vec1, vec2)
        norm_vec1 = np.linalg.norm(vec1)
        norm_vec2 = np.linalg.norm(vec2)

        if norm_vec1 == 0 or norm_vec2 == 0:
            return 0.0

        return dot_product / (norm_vec1 * norm_vec2)

    def generate_signal(self, current_signals: dict) -> int:
        """
        Generates an echo signal by comparing current market signals to historical ones.

        :param current_signals: A dictionary of the current signals.
        :return: 1 for a bullish echo, -1 for a bearish echo, 0 for no significant echo.
        """
        logger.debug(f"Executing {__name__}.generate_signal...")
        if self.historical_signatures_df.empty:
            logger.debug("No historical signatures in cache to analyze. No echo signal.")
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

        current_vector = np.array(vec_list)
        logger.debug(f"Current signal vector for echo analysis: {current_vector}")

        strong_echoes = []
        for _, row in self.historical_signatures_df.iterrows():
            historical_vector = row[self.signal_keys].values

            similarity = self._cosine_similarity(current_vector, historical_vector)

            if similarity >= self.similarity_threshold:
                outcome = row['outcome']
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
