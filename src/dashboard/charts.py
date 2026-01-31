import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd

def create_parameter_pnl_correlation_chart(df_evo: pd.DataFrame, df_pnl: pd.DataFrame, param_name: str, param_cols: list = None) -> go.Figure:
    """
    Creates a Dual-Axis chart correlating a strategy parameter's evolution with the cumulative PnL.
    Adds vertical lines (Event Markers) for each optimization event and annotated tooltips.

    Args:
        df_evo: DataFrame with optimization history.
        df_pnl: DataFrame with cumulative PnL history.
        param_name: The specific parameter to plot as the primary line.
        param_cols: List of all parameter columns to track changes for in the tooltip.
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # Ensure df_evo is sorted
    df_evo = df_evo.sort_values('datetime')

    # Default param_cols if not provided
    if param_cols is None:
        param_cols = [param_name]

    # Generate Annotated Tooltips
    hover_texts = []
    prev_row = None

    for _, row in df_evo.iterrows():
        date_str = row['datetime'].strftime('%Y-%m-%d %H:%M')
        changes = []

        if prev_row is None:
            # Initial state
            changes.append("<b>Initial Parameters:</b>")
            for col in param_cols:
                if col in row:
                    changes.append(f"{col}: {row[col]}")
        else:
            # Compare with previous
            has_changes = False
            for col in param_cols:
                if col in row and col in prev_row:
                    val = row[col]
                    prev = prev_row[col]
                    if val != prev:
                        has_changes = True
                        try:
                            diff = val - prev
                            sign = "+" if diff > 0 else ""
                            # Format floats nicely
                            if isinstance(diff, float):
                                diff_str = f"({sign}{diff:.4g})"
                            else:
                                diff_str = f"({sign}{diff})"
                        except:
                            diff_str = ""

                        changes.append(f"{col}: {prev} -> {val} <b>{diff_str}</b>")

            if not has_changes:
                changes.append("No parameter changes (Optimization Retained)")
            else:
                changes.insert(0, "<b>Changes:</b>")

        # Combine into HTML string
        tooltip = f"<b>Event: {date_str}</b><br>" + "<br>".join(changes)
        hover_texts.append(tooltip)

        prev_row = row

    # Add Parameter Trace (Step Line) with Custom Tooltips
    fig.add_trace(
        go.Scatter(
            x=df_evo['datetime'],
            y=df_evo[param_name],
            name=f"{param_name} (Left)",
            mode='lines+markers',
            line=dict(shape='hv', width=3),
            marker=dict(size=8),
            text=hover_texts,
            hoverinfo='text'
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
