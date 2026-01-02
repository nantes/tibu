import logging
from .base import BaseStrategy

logger = logging.getLogger(__name__)

class PanicReversionStrategy(BaseStrategy):
    """
    NEXUS Core Strategy: Panic Reversion & Breakout.

    This strategy is designed for high-volatility environments. It acts on strong,
    sudden technical signals (liquidation candles or volatility spikes) and uses
    the sentiment context to decide its execution logic.

    - Default Mode: 'Catch the Knife' (Mean Reversion). When a strong technical
      signal appears without a corresponding system-wide panic, the strategy
      assumes it's an overreaction or a localized liquidation cascade. It will
      trade *against* the direction of the spike, anticipating a quick bounce.

    - Panic Mode: 'Breakout'. If a strong technical signal is accompanied by a
      systemic panic signal (detected by the SentimentAnalyzer), the strategy
      assumes the move is justified and will trade *in the same direction* as
      the spike, aiming to ride the panic-induced breakout.
    """

    def __init__(self, params: dict = None):
        logger.info("Initializing PanicReversionStrategy...")
        self.params = params or {}

    def analyze(self, market_data: dict) -> str:
        """
        Analyzes market data to generate a trading signal based on the Panic Reversion logic.
        """
        logger.debug("Executing PanicReversionStrategy analysis...")

        technical_signal_data = market_data.get('technical_signal', {})
        technical_signal = technical_signal_data.get('signal', 0) if isinstance(technical_signal_data, dict) else technical_signal_data

        sentiment_analysis = market_data.get('sentiment_analysis', {})
        is_panic = sentiment_analysis.get('frenzy_mode_active', False)

        if technical_signal == 0:
            logger.debug("No technical trigger. Signal: NEUTRAL.")
            return 'NEUTRAL'

        # A technical signal of 1 means a sharp price DROP (bullish reversal potential).
        # A technical signal of -1 means a sharp price PUMP (bearish reversal potential).

        if is_panic:
            # BREAKOUT LOGIC: Trade WITH the momentum.
            if technical_signal == 1: # Price is dropping, follow it down.
                logger.info("Signal: SHORT (Breakout - Panic Detected)")
                return 'SHORT'
            elif technical_signal == -1: # Price is pumping, follow it up.
                logger.info("Signal: LONG (Breakout - Panic Detected)")
                return 'LONG'
        else:
            # CATCH THE KNIFE LOGIC: Trade AGAINST the momentum (reversion).
            if technical_signal == 1: # Price dropped, buy the dip.
                logger.info("Signal: LONG (Catch the Knife - Reversion Expected)")
                return 'LONG'
            elif technical_signal == -1: # Price pumped, sell the top.
                logger.info("Signal: SHORT (Catch the Knife - Reversion Expected)")
                return 'SHORT'

        return 'NEUTRAL'
