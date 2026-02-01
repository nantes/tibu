import plotly.graph_objects as go
import plotly.express as px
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

def create_logic_state_heatmap(df_evo: pd.DataFrame, logic_cols: list) -> go.Figure:
    """
    Creates a heatmap visualization for boolean logic switches over time.
    X-axis: Time
    Y-axis: Logic Switch Name
    Color: Red (0/OFF) or Green (1/ON)
    """
    if df_evo.empty or not logic_cols:
         return go.Figure()

    # Filter data
    # Ensure logic_cols exist in dataframe
    valid_cols = [c for c in logic_cols if c in df_evo.columns]
    if not valid_cols:
        return go.Figure()

    df_logic = df_evo[['datetime'] + valid_cols].copy()

    # Sort
    df_logic = df_logic.sort_values('datetime')

    # Transpose for Heatmap: Rows = Logic Switches, Cols = Time
    # set_index to datetime so transpose uses it as columns
    df_pivot = df_logic.set_index('datetime')[valid_cols].transpose()

    # Create Heatmap
    # x = timestamps (columns of pivoted df)
    # y = switch names (index of pivoted df)
    # z = values

    fig = px.imshow(
        df_pivot,
        x=df_pivot.columns,
        y=df_pivot.index,
        color_continuous_scale=[[0, 'red'], [1, 'green']],
        zmin=0,
        zmax=1,
        labels=dict(x="Optimization Event", y="Logic Module", color="State")
    )

    # Update Layout
    fig.update_layout(
        title="Evolution of Adaptive Logic Architecture (Green=ON, Red=OFF)",
        xaxis_title="Optimization Event",
        yaxis_title="Logic Module",
        coloraxis_showscale=False # Hide color bar as it's binary
    )

    # Custom hover template
    # %{x} is time, %{y} is switch name, %{z} is value
    fig.update_traces(
        hovertemplate="<b>%{y}</b><br>Time: %{x}<br>State: %{z}<extra></extra>"
    )

    return fig


def create_mutation_rate_chart(df_evo: pd.DataFrame) -> go.Figure:
    """
    Creates a line chart showing the final mutation rate used in the genetic algorithm
    for each optimization session.
    """
    if df_evo.empty or '_final_mutation_rate' not in df_evo.columns:
        return go.Figure()

    df_plot = df_evo.copy().sort_values('datetime')
    # Filter out NaNs
    df_plot = df_plot.dropna(subset=['_final_mutation_rate'])

    if df_plot.empty:
        return go.Figure()

    fig = px.line(
        df_plot,
        x='datetime',
        y='_final_mutation_rate',
        title="Evolution of Adaptive Mutation Rate",
        markers=True
    )

    fig.update_layout(
        xaxis_title="Optimization Event",
        yaxis_title="Final Mutation Rate",
    )

    # Add a horizontal line for the default/base rate if meaningful,
    # but here the range is dynamic so just the trend is interesting.

    return fig

def create_categorical_scatter_chart(df_evo: pd.DataFrame, cat_col: str) -> go.Figure:
    """
    Creates a scatter chart for a categorical parameter evolution.
    """
    if df_evo.empty or cat_col not in df_evo.columns:
        return go.Figure()

    df_plot = df_evo.copy().sort_values('datetime')

    # Create the figure
    fig = go.Figure()

    # Add trace
    fig.add_trace(go.Scatter(
        x=df_plot['datetime'],
        y=df_plot[cat_col],
        mode='markers+lines',
        name=cat_col,
        line=dict(shape='hv'), # Step line to show state persistence
        marker=dict(size=10, symbol='square')
    ))

    fig.update_layout(
        title=f"Evolution of {cat_col}",
        xaxis_title="Optimization Event",
        yaxis_title="Selected Style",
        yaxis=dict(type='category') # Ensure categorical axis
    )

    return fig
