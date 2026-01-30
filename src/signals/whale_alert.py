import logging
import time
from src.data.whale_alert_fetcher import WhaleAlertFetcher

logger = logging.getLogger(__name__)

class WhaleAlertAnalyzer:
    """
    Analyzes large transactions to detect whale accumulation (bullish) or distribution (bearish).
    """
    def __init__(self, min_value_usd=500000, fetch_interval_seconds=3600):
        self.fetcher = WhaleAlertFetcher()
        self.min_value_usd = min_value_usd
        self.fetch_interval_seconds = fetch_interval_seconds

    def get_signal(self, slug: str) -> float:
        """
        Generates a signal based on net flow of whale transactions to/from exchanges.

        Returns:
            float: Signal between -1.0 (Bearish/Dump) and 1.0 (Bullish/Accumulation).
                   Returns 0.0 if no data or neutral flow.
        """
        # Fetch transactions for the configured interval (default 1h)
        start_time = int(time.time()) - self.fetch_interval_seconds

        try:
            transactions = self.fetcher.fetch_transactions(
                slug=slug,
                min_value_usd=self.min_value_usd,
                start_time=start_time
            )
        except Exception as e:
            logger.error(f"Error executing Whale Alert analysis for {slug}: {e}")
            return 0.0

        if not transactions:
            return 0.0

        inflow_volume = 0.0
        outflow_volume = 0.0

        count_in = 0
        count_out = 0

        for tx in transactions:
            # Extract owner types safely
            from_data = tx.get('from', {})
            to_data = tx.get('to', {})

            from_owner_type = from_data.get('owner_type', 'unknown')
            to_owner_type = to_data.get('owner_type', 'unknown')

            amount_usd = tx.get('amount_usd', 0)

            # Logic:
            # 1. Wallet (Unknown) -> Exchange: BEARISH (Potential Dump)
            # 2. Exchange -> Wallet (Unknown): BULLISH (Accumulation/Cold Storage)

            is_from_exchange = from_owner_type == 'exchange'
            is_to_exchange = to_owner_type == 'exchange'

            if not is_from_exchange and is_to_exchange:
                # Inflow to Exchange
                inflow_volume += amount_usd
                count_in += 1
            elif is_from_exchange and not is_to_exchange:
                # Outflow from Exchange
                outflow_volume += amount_usd
                count_out += 1

            # Exchange -> Exchange or Wallet -> Wallet are considered neutral here.

        total_significant_volume = inflow_volume + outflow_volume

        if total_significant_volume == 0:
            logger.debug(f"Whale Alert {slug}: No significant exchange flows in last {self.fetch_interval_seconds}s.")
            return 0.0

        # Net Flow = Outflow - Inflow
        # If Outflow > Inflow (Positive Net Flow) -> Bullish -> Signal > 0
        # If Inflow > Outflow (Negative Net Flow) -> Bearish -> Signal < 0

        net_flow = outflow_volume - inflow_volume

        # Normalize to [-1, 1]
        # Logic: If 100% is outflow, signal is 1. If 100% is inflow, signal is -1.
        signal = net_flow / total_significant_volume

        logger.info(
            f"Whale Alert Analysis for {slug}: "
            f"Inflow=${inflow_volume:,.0f} ({count_in} txs) | "
            f"Outflow=${outflow_volume:,.0f} ({count_out} txs) | "
            f"Net=${net_flow:,.0f} | Signal={signal:.2f}"
        )

        return signal
