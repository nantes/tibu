import pytest
import pandas as pd
from datetime import datetime
from src.dashboard.charts import create_parameter_pnl_correlation_chart

def test_chart_creation_and_event_markers():
    # Setup Data
    df_evo = pd.DataFrame({
        'datetime': [datetime(2023, 1, 1), datetime(2023, 1, 5)],
        'rsi_len': [14, 21]
    })

    df_pnl = pd.DataFrame({
        'datetime': [datetime(2023, 1, 1), datetime(2023, 1, 3), datetime(2023, 1, 5)],
        'cumulative_pnl': [1.0, 1.1, 1.05]
    })

    # Call Function
    fig = create_parameter_pnl_correlation_chart(df_evo, df_pnl, 'rsi_len')

    # Verify Layout Shapes (Vertical Lines)
    # Plotly stores shapes in layout.shapes tuple/list
    shapes = fig.layout.shapes

    # We expect 2 vertical lines (one for each entry in df_evo)
    assert len(shapes) == 2

    # Check properties of the first shape
    line1 = shapes[0]
    assert line1.type == 'line'
    assert line1.line.dash == 'dash'

    # Verify traces: 1 for param, 1 for pnl
    assert len(fig.data) == 2

def test_chart_empty_pnl():
    df_evo = pd.DataFrame({
        'datetime': [datetime(2023, 1, 1)],
        'rsi_len': [14]
    })
    df_pnl = pd.DataFrame()

    fig = create_parameter_pnl_correlation_chart(df_evo, df_pnl, 'rsi_len')

    # Should still have the parameter trace and 1 vertical line
    # PnL trace should be missing
    assert len(fig.data) == 1
    assert len(fig.layout.shapes) == 1

def test_chart_hover_text_annotations():
    # Setup Data with multiple parameters
    df_evo = pd.DataFrame({
        'datetime': [datetime(2023, 1, 1), datetime(2023, 1, 2), datetime(2023, 1, 3)],
        'rsi_len': [14, 16, 16],
        'sma_len': [50, 50, 45]
    })

    # Dummy PnL
    df_pnl = pd.DataFrame({
        'datetime': [datetime(2023, 1, 1), datetime(2023, 1, 3)],
        'cumulative_pnl': [1.0, 1.1]
    })

    param_cols = ['rsi_len', 'sma_len']

    # Call Function
    fig = create_parameter_pnl_correlation_chart(df_evo, df_pnl, 'rsi_len', param_cols=param_cols)

    # Get Parameter Trace (should be index 0)
    param_trace = fig.data[0]

    # Verify Hover Info settings
    assert param_trace.hoverinfo == 'text'

    hover_texts = param_trace.text
    assert len(hover_texts) == 3

    # Check Point 1: Initial
    assert "Initial Parameters:" in hover_texts[0]
    assert "rsi_len: 14" in hover_texts[0]
    assert "sma_len: 50" in hover_texts[0]

    # Check Point 2: rsi_len changed
    # rsi_len: 14 -> 16 (+2)
    assert "Changes:" in hover_texts[1]
    assert "rsi_len: 14 -> 16" in hover_texts[1]
    assert "(+2)" in hover_texts[1]
    # sma_len should NOT be listed as a change (it stayed 50)
    assert "sma_len" not in hover_texts[1]

    # Check Point 3: sma_len changed
    # sma_len: 50 -> 45 (-5)
    assert "Changes:" in hover_texts[2]
    assert "sma_len: 50 -> 45" in hover_texts[2]
    assert "(-5)" in hover_texts[2]
    # rsi_len should NOT be listed as a change (it stayed 16)
    assert "rsi_len" not in hover_texts[2]
