import sqlite3
import pandas as pd
import numpy as np
from src.database.manager import DB_FILE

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
        if not 0 < similarity_threshold <= 1.0:
            raise ValueError("Similarity threshold must be between 0 and 1.")
        self.similarity_threshold = similarity_threshold
        self.db_file = db_file or DB_FILE
        # Define the order of signals to ensure consistency
        self.signal_keys = ['technical_signal', 'sentiment_signal', 'derivatives_signal', 'onchain_signal', 'volatility_value']

    def _fetch_signatures(self, conn) -> pd.DataFrame:
        """Fetches all historical trade signatures from the database."""
        try:
            df = pd.read_sql_query("SELECT * FROM trade_signatures", conn)
            return df
        except pd.io.sql.DatabaseError:
            # This can happen if the table doesn't exist yet, which is fine.
            return pd.DataFrame()

    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculates the cosine similarity between two vectors."""
        # Replace any None/NaN values with 0 for calculation
        vec1 = np.nan_to_num(vec1.astype(float))
        vec2 = np.nan_to_num(vec2.astype(float))

        dot_product = np.dot(vec1, vec2)
        norm_vec1 = np.linalg.norm(vec1)
        norm_vec2 = np.linalg.norm(vec2)

        if norm_vec1 == 0 or norm_vec2 == 0:
            return 0.0  # Avoid division by zero

        return dot_product / (norm_vec1 * norm_vec2)

    def generate_signal(self, current_signals: dict) -> int:
        """
        Generates an echo signal by comparing current market signals to historical ones.

        :param current_signals: A dictionary of the current signals, with keys matching
                                the signal names (e.g., 'technical', 'sentiment').
        :return: 1 for a bullish echo, -1 for a bearish echo, 0 for no significant echo.
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                historical_signatures = self._fetch_signatures(conn)
        except sqlite3.Error as e:
            print(f"EchoSense DB Error: Could not connect or read from trade_signatures. {e}")
            return 0

        if historical_signatures.empty:
            print("EchoSense: No historical signatures found to analyze. No signal.")
            return 0

        # Prepare the current signal vector, ensuring correct order and mapping
        vec_list = []
        for key in self.signal_keys:
            signal_name = key.replace('_signal', '').replace('_value', '')
            signal_value = current_signals.get(signal_name)

            # The sentiment signal is nested in a dict, extract the numerical value
            if signal_name == 'sentiment' and isinstance(signal_value, dict):
                vec_list.append(signal_value.get('signal', 0))
            else:
                vec_list.append(signal_value)

        current_vector = np.array(vec_list)

        strong_echoes = []
        for _, row in historical_signatures.iterrows():
            historical_vector = row[self.signal_keys].values

            similarity = self._cosine_similarity(current_vector, historical_vector)

            if similarity >= self.similarity_threshold:
                outcome = row['outcome']
                if outcome == 'WIN':
                    strong_echoes.append(1)
                elif outcome == 'LOSS':
                    strong_echoes.append(-1)

        if not strong_echoes:
            return 0  # No patterns found above the similarity threshold

        # If the sum is positive, winning echoes dominate. If negative, losing echoes dominate.
        final_signal = np.sign(sum(strong_echoes))

        if final_signal != 0:
            print(f"EchoSense Signal: {final_signal}. Found {len(strong_echoes)} similar past trades ({strong_echoes.count(1)} WINs, {strong_echoes.count(-1)} LOSSes).")

        return int(final_signal)
