import logging
import time
from src.data.whale_alert_fetcher import WhaleAlertFetcher

logger = logging.getLogger(__name__)

class WhaleAlertAnalyzer:
    """
    Analyzes large transactions to detect whale accumulation (bullish), distribution (bearish),
    or massive turbulence (danger).
    """
    def __init__(self, min_value_usd=500000, fetch_interval_seconds=3600, turbulence_threshold_usd=10000000, shadow_threshold=3.0, volatility_sensitivity=0.5):
        self.fetcher = WhaleAlertFetcher()
        self.min_value_usd = min_value_usd
        self.fetch_interval_seconds = fetch_interval_seconds
        self.turbulence_threshold_usd = turbulence_threshold_usd # 10M USD default for Danger Zone
        self.shadow_threshold = shadow_threshold
        self.volatility_sensitivity = volatility_sensitivity

    def get_signal(self, slug: str, volatility: float = 0.0, shadow_threshold: float = None, volatility_sensitivity: float = None) -> float:
        """
        Generates a signal based on net flow of whale transactions to/from exchanges.

        Args:
            slug: The asset slug (e.g., 'bitcoin').
            volatility: Current Normalized ATR (NATR) percentage. Used to adjust risk appetite.
            shadow_threshold: Override for the base shadow ratio threshold.
            volatility_sensitivity: Override for the volatility sensitivity factor.

        Returns:
            float: Signal between -1.0 (Bearish/Dump) and 1.0 (Bullish/Accumulation).
                   Returns -2.0 (DANGER/TURBULENCE) if huge contradictory flows are detected.
                   Returns 0.0 if no data or neutral flow.
        """
        # Determine effective parameters (Config defaults vs Overrides)
        current_shadow_threshold = shadow_threshold if shadow_threshold is not None else self.shadow_threshold
        current_vol_sensitivity = volatility_sensitivity if volatility_sensitivity is not None else self.volatility_sensitivity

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

        # --- WHALE TURBULENCE CHECK (Evasion Protocol) ---
        # If both inflow AND outflow are massive (e.g. > 10M USD each), it means Whales are fighting.
        # The water is churning with blood. Small sharks get eaten in crossfire.
        if inflow_volume > self.turbulence_threshold_usd and outflow_volume > self.turbulence_threshold_usd:
            # SHADOWING PROTOCOL CHECK
            # Dynamic Threshold Calculation:
            # High Volatility -> Higher Risk -> Higher Threshold required to engage.
            # Effective Threshold = Base + (Volatility * Sensitivity)
            effective_threshold = current_shadow_threshold + (volatility * current_vol_sensitivity)

            max_vol = max(inflow_volume, outflow_volume)
            min_vol = min(inflow_volume, outflow_volume)

            # Avoid division by zero (unlikely here due to threshold check, but safe)
            ratio = max_vol / min_vol if min_vol > 0 else 999.0

            if ratio > effective_threshold:
                # One side is winning clearly enough to overcome the volatility risk. Join them cautiously.
                is_bullish = outflow_volume > inflow_volume
                shadow_signal = 0.5 if is_bullish else -0.5
                action = "ACCUMULATION (Bullish)" if is_bullish else "DUMP (Bearish)"

                logger.info(
                    f"🐋 WHALE SHADOWING ACTIVATED for {slug}! "
                    f"Turbulence detected. Ratio {ratio:.2f} > Effective Threshold {effective_threshold:.2f} "
                    f"(Base {current_shadow_threshold} + Vol {volatility:.2f} * {current_vol_sensitivity}). "
                    f"Dominant side: {action}. Returning Shadow Signal ({shadow_signal})."
                )
                return shadow_signal
            else:
                logger.warning(
                    f"🚨 WHALE TURBULENCE DETECTED for {slug}! "
                    f"Inflow=${inflow_volume:,.0f} vs Outflow=${outflow_volume:,.0f}. "
                    f"Ratio {ratio:.2f} < Effective Threshold {effective_threshold:.2f} "
                    f"(Base {current_shadow_threshold} + Vol {volatility:.2f} * {current_vol_sensitivity}). "
                    "Risk too high. EVASIVE ACTION: RETURNING DANGER SIGNAL (-2.0)."
                )
                return -2.0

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
