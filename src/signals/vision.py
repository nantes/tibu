import logging
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

def find_extrema(series, window=5):
    """
    Finds local peaks and valleys in a series.
    A peak is a point higher than its neighbors within the 'window'.
    """
    peaks = []
    valleys = []

    for i in range(window, len(series) - window):
        subset = series.iloc[i - window : i + window + 1]
        current_val = series.iloc[i]

        # Check for peak
        if current_val == subset.max():
            # Avoid duplicate consecutive peaks at same level (plateaus)
            if not peaks or peaks[-1][1] != current_val or i - peaks[-1][0] > window:
                peaks.append((i, current_val))

        # Check for valley
        if current_val == subset.min():
            if not valleys or valleys[-1][1] != current_val or i - valleys[-1][0] > window:
                valleys.append((i, current_val))

    return peaks, valleys

def detect_double_top_bottom(peaks, valleys, tolerance=0.01):
    """
    Detects Double Top or Double Bottom patterns.
    """
    signal = 0

    # Double Top
    if len(peaks) >= 2:
        p1 = peaks[-2][1]
        p2 = peaks[-1][1]
        if abs(p1 - p2) / p1 < tolerance:
            logger.info(f"Vision Sense: Double Top detected ({p1:.2f}, {p2:.2f})")
            signal = -1

    # Double Bottom
    if len(valleys) >= 2:
        v1 = valleys[-2][1]
        v2 = valleys[-1][1]
        if abs(v1 - v2) / v1 < tolerance:
            logger.info(f"Vision Sense: Double Bottom detected ({v1:.2f}, {v2:.2f})")
            signal = 1

    return signal

def detect_head_and_shoulders(peaks, valleys, tolerance=0.01):
    """
    Detects Head and Shoulders (H&S) or Inverse H&S.
    H&S: Shoulder1 < Head > Shoulder2
    Inverse H&S: Shoulder1 > Head < Shoulder2
    """
    signal = 0

    # Head and Shoulders (Bearish)
    if len(peaks) >= 3:
        s1 = peaks[-3][1]
        head = peaks[-2][1]
        s2 = peaks[-1][1]

        if head > s1 and head > s2:
            # Check if shoulders are roughly at the same level
            if abs(s1 - s2) / s1 < tolerance:
                logger.info(f"Vision Sense: Head and Shoulders detected (S1:{s1:.2f}, H:{head:.2f}, S2:{s2:.2f})")
                signal = -1

    # Inverse Head and Shoulders (Bullish)
    if len(valleys) >= 3:
        s1 = valleys[-3][1]
        head = valleys[-2][1]
        s2 = valleys[-1][1]

        if head < s1 and head < s2:
            if abs(s1 - s2) / s1 < tolerance:
                logger.info(f"Vision Sense: Inverse Head and Shoulders detected (S1:{s1:.2f}, H:{head:.2f}, S2:{s2:.2f})")
                signal = 1

    return signal

def detect_triangles(peaks, valleys, lookback=5):
    """
    Detects if the price is forming a triangle (converging or descending/ascending).
    """
    if len(peaks) < 3 or len(valleys) < 3:
        return 0

    recent_peak_indices = [p[0] for p in peaks[-lookback:]]
    recent_peak_values = [p[1] for p in peaks[-lookback:]]

    recent_valley_indices = [v[0] for v in valleys[-lookback:]]
    recent_valley_values = [v[1] for v in valleys[-lookback:]]

    # Check peak trend (Resistance)
    peak_slope = np.polyfit(recent_peak_indices, recent_peak_values, 1)[0]
    # Check valley trend (Support)
    valley_slope = np.polyfit(recent_valley_indices, recent_valley_values, 1)[0]

    # Symmetrical Triangle (Converging)
    if peak_slope < 0 and valley_slope > 0:
        # Volatility is compressing, breakout could be either way.
        # But for now we mark it as neutral or look for the previous trend.
        return 0

    # Ascending Triangle (Bullish) - Flat top, rising bottoms
    if abs(peak_slope) < 0.001 and valley_slope > 0.01:
        logger.info("Vision Sense: Ascending Triangle detected.")
        return 1

    # Descending Triangle (Bearish) - Flat bottom, falling tops
    if abs(valley_slope) < 0.001 and peak_slope < -0.01:
        logger.info("Vision Sense: Descending Triangle detected.")
        return -1

    return 0

def get_vision_signal(context, window: int = 5, tolerance: float = 0.01) -> int:
    """
    Analyzes the 'visual' patterns of the price chart.
    Returns: 1 (Bullish), -1 (Bearish), 0 (Neutral)
    """
    try:
        df = context.price_df
        if len(df) < 50:
            return 0

        close = df['close']
        peaks, valleys = find_extrema(close, window=window)

        # We combine signals. Priorities can be set.
        hs_signal = detect_head_and_shoulders(peaks, valleys, tolerance=tolerance)
        dtb_signal = detect_double_top_bottom(peaks, valleys, tolerance=tolerance)

        tri_signal = detect_triangles(peaks, valleys, lookback=window)

        # Confluence of vision signals
        if hs_signal != 0:
            return hs_signal
        if dtb_signal != 0:
            return dtb_signal
        if tri_signal != 0:
            return tri_signal

        return 0
    except Exception as e:
        logger.error(f"Error in Vision Sense: {e}")
        return 0
