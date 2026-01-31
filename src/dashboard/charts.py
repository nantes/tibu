import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd

def create_parameter_pnl_correlation_chart(df_evo: pd.DataFrame, df_pnl: pd.DataFrame, param_name: str) -> go.Figure:
    """
    Creates a Dual-Axis chart correlating a strategy parameter's evolution with the cumulative PnL.
    Adds vertical lines (Event Markers) for each optimization event.
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # Add Parameter Trace (Step Line)
    fig.add_trace(
        go.Scatter(
            x=df_evo['datetime'],
            y=df_evo[param_name],
            name=f"{param_name} (Left)",
            mode='lines+markers',
            line=dict(shape='hv', width=3),
            marker=dict(size=8)
        ),
        secondary_y=False,
    )

    # Add PnL Trace (Continuous Line)
    if not df_pnl.empty:
        fig.add_trace(
            go.Scatter(
                x=df_pnl['datetime'],
                y=df_pnl['cumulative_pnl'],
                name="Cumulative PnL (Right)",
                mode='lines',
                line=dict(color='green', width=2, dash='dot')
            ),
            secondary_y=True,
        )

    # Add Vertical Lines for Optimization Events (Event Markers)
    # We iterate through unique optimization timestamps
    for date in df_evo['datetime'].unique():
        fig.add_vline(
            x=date,
            line_width=1,
            line_dash="dash",
            line_color="gray",
            opacity=0.5
        )

    # Layout Updates
    fig.update_layout(
        title_text=f"Correlation: {param_name} vs Cumulative PnL",
        hovermode="x unified"
    )
    fig.update_xaxes(title_text="Date")
    fig.update_yaxes(title_text=param_name, secondary_y=False)
    fig.update_yaxes(title_text="Cumulative PnL (Multiplier)", secondary_y=True)

    return fig
