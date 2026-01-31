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
