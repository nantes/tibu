import pytest
import pandas as pd
import plotly.graph_objects as go
from src.dashboard.charts import create_logic_state_heatmap

def test_create_logic_state_heatmap_creates_figure():
    # Setup mock data
    data = {
        'datetime': pd.to_datetime(['2023-01-01 10:00', '2023-01-01 11:00']),
        'use_volatility_filter': [1, 0],
        'use_echo_signal': [1, 1],
        'rsi_len': [14, 21] # Should be ignored if not passed in logic_cols
    }
    df = pd.DataFrame(data)
    logic_cols = ['use_volatility_filter', 'use_echo_signal']

    # Execute
    fig = create_logic_state_heatmap(df, logic_cols)

    # Verify
    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 1
    # Check if it's a heatmap
    # px.imshow usually produces a Heatmap trace, sometimes Image
    assert fig.data[0].type in ['heatmap', 'image']

    # Check data content (z values)
    # Since we used px.imshow, z values might be in data[0].z
    z_values = fig.data[0].z

    # Check dimensions
    assert len(z_values) == 2 # 2 switches
    assert len(z_values[0]) == 2 # 2 timestamps

def test_create_logic_state_heatmap_empty_df():
    df = pd.DataFrame()
    logic_cols = ['use_volatility_filter']
    fig = create_logic_state_heatmap(df, logic_cols)
    assert isinstance(fig, go.Figure)
    # Plotly express might return an empty figure or figure with empty trace
    # Our implementation returns go.Figure() if empty
    assert len(fig.data) == 0

def test_create_logic_state_heatmap_missing_cols():
    data = {
        'datetime': pd.to_datetime(['2023-01-01']),
        'other_param': [1]
    }
    df = pd.DataFrame(data)
    logic_cols = ['use_volatility_filter'] # Not in df

    fig = create_logic_state_heatmap(df, logic_cols)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 0
