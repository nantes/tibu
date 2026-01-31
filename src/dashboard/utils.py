import streamlit as st
import pandas as pd

def check_stability_and_alert(df: pd.DataFrame, threshold: float = 0.5):
    """
    Checks if any regime has a stability score below the threshold.
    If so, displays a Streamlit error message.
    """
    if df is None or df.empty or 'Stability Score Numeric' not in df.columns:
        return

    # Ensure numeric type just in case, though caller should handle it.
    # We assume 'Stability Score Numeric' is already prepared by caller or we can force it here.
    # To be safe, we work with what we have.

    unstable_regimes = df[df['Stability Score Numeric'] < threshold]

    if not unstable_regimes.empty:
        # Format the message
        regimes_list = unstable_regimes['Regime'].tolist()
        scores_list = unstable_regimes['Stability Score Numeric'].tolist()

        details = ", ".join([f"{r} ({s:.2f})" for r, s in zip(regimes_list, scores_list)])

        st.error(f"⚠️ CRITICAL: Strategy stability for regime(s) is critically low: {details}. Re-optimization recommended.")
