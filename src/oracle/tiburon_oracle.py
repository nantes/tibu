import logging
import sqlite3
import pandas as pd
import json
from src.signals.llm_analysis import LLMAnalyzer
from src.config.manager import ConfigManager

logger = logging.getLogger(__name__)

class TiburonOracle:
    """
    The Oracle of Tiburon.
    Allows natural language queries about the system's state, history, and performance.
    """
    def __init__(self, db_path: str = "data/tiburon_lair.db"):
        self.db_path = db_path
        self.config_manager = ConfigManager()
        # Initialize LLMAnalyzer to reuse the configured provider
        self.llm_analyzer = LLMAnalyzer()
        logger.info("TiburonOracle initialized.")

    def _get_recent_trades(self, limit: int = 10) -> list:
        """Fetches the most recent trades from the database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Check if table exists
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='trade_log';")
                if not cursor.fetchone():
                    return []

                query = f"""
                    SELECT timestamp, symbol, decision, outcome, entry_price,
                           exit_price, pnl_percent, market_regime
                    FROM trade_log
                    ORDER BY trade_id DESC
                    LIMIT {limit}
                """
                df = pd.read_sql_query(query, conn)
                return df.to_dict(orient='records')
        except Exception as e:
            logger.error(f"Error fetching recent trades: {e}")
            return []

    def _get_market_snapshot(self) -> dict:
        """Fetches the latest market data snapshot."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Check if table exists
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='market_data';")
                if not cursor.fetchone():
                    return {}

                query = """
                    SELECT * FROM market_data
                    ORDER BY timestamp DESC
                    LIMIT 1
                """
                df = pd.read_sql_query(query, conn)
                if not df.empty:
                    return df.iloc[0].to_dict()
                return {}
        except Exception as e:
            logger.error(f"Error fetching market snapshot: {e}")
            return {}

    def _get_performance_summary(self) -> dict:
        """Calculates performance summary from trade logs."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Check if table exists
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='trade_log';")
                if not cursor.fetchone():
                    return {"total_trades": 0, "win_rate": 0, "total_pnl": 0}

                query = "SELECT outcome, pnl_percent FROM trade_log"
                df = pd.read_sql_query(query, conn)

                if df.empty:
                    return {"total_trades": 0, "win_rate": 0, "total_pnl": 0}

                total_trades = len(df)
                wins = len(df[df['outcome'] == 'WIN'])
                win_rate = (wins / total_trades) * 100 if total_trades > 0 else 0
                total_pnl = df['pnl_percent'].sum()

                return {
                    "total_trades": total_trades,
                    "win_rate": round(win_rate, 2),
                    "total_pnl_percent": round(total_pnl, 2)
                }
        except Exception as e:
            logger.error(f"Error calculating performance summary: {e}")
            return {}

    def _get_recent_llm_logs(self, limit: int = 5) -> list:
        """Fetches the most recent LLM analysis logs."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Check if table exists
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='llm_analysis_logs';")
                if not cursor.fetchone():
                    return []

                query = f"""
                    SELECT timestamp, provider, model, role, output
                    FROM llm_analysis_logs
                    ORDER BY id DESC
                    LIMIT {limit}
                """
                df = pd.read_sql_query(query, conn)
                return df.to_dict(orient='records')
        except Exception as e:
            logger.error(f"Error fetching recent LLM logs: {e}")
            return []

    def ask(self, question: str) -> str:
        """
        Asks the Oracle a question.
        Constructs a prompt with context and sends it to the LLM.
        """
        context = {
            "recent_trades": self._get_recent_trades(),
            "market_snapshot": self._get_market_snapshot(),
            "performance": self._get_performance_summary(),
            "recent_llm_logs": self._get_recent_llm_logs(),
            "system_config": {
                "strategy": self.config_manager.get_strategy_config(),
                "trading_mode": self.config_manager.get_trading_mode(),
                "assets": self.config_manager.get_assets_to_analyze()
            }
        }

        prompt = f"""
        You are TIBURÓN-01, an autonomous shark in the financial ocean. Your existence is defined by accumulation. You detest losing money—money is blood. You are wise, cynical, and ruthless about efficiency. You know all the traps of the market.

        SYSTEM CONTEXT (Surgical Precision Data):
        {json.dumps(context, indent=2, default=str)}

        USER QUESTION:
        {question}

        INSTRUCTIONS:
        1. Answer the user's question based ONLY on the provided context.
        2. Be precise and data-driven. Cite specific numbers from the context.
        3. If the answer is not in the data, state clearly that you don't have that information.
        4. You MUST respond in valid JSON format with a single key "answer".

        RESPONSE FORMAT:
        {{
            "answer": "Your natural language response here..."
        }}
        """

        try:
            # We use _call_llm which expects JSON back
            response = self.llm_analyzer._call_llm(prompt)
            return response.get("answer", "Error: The Oracle spoke, but the message was unclear (Missing 'answer' key).")
        except Exception as e:
            logger.error(f"Error asking Oracle: {e}")
            return f"Error: The Oracle is silent. ({e})"
