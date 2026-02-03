import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from src.dashboard.data import get_trades_df, get_market_data_df, get_performance_metrics, get_llm_performance_metrics, get_strategy_parameter_history, get_cumulative_pnl_history, get_system_metrics
from src.dashboard.utils import check_stability_and_alert
from src.dashboard.charts import create_parameter_pnl_correlation_chart, create_logic_state_heatmap, create_categorical_scatter_chart, create_mutation_rate_chart
from src.config.manager import ConfigManager
from src.oracle.tiburon_oracle import TiburonOracle

st.set_page_config(page_title="TIBURÓN-01 Dashboard", layout="wide")

st.title("TIBURÓN-01: Autonomous Architect Dashboard")

# Constants
LOGIC_SWITCHES = [
    "use_volatility_filter",
    "use_abyssal_override",
    "use_echo_signal",
    "use_sentiment_frenzy",
    "use_ecosystem_veto",
    "use_timeframe_alignment"
]

# Sidebar
page = st.sidebar.selectbox("Navigation", ["Overview", "Performance", "Market Data", "Agent Intelligence", "System Health", "Oracle"])

# Refresh button
if st.sidebar.button("Refresh Data"):
    st.rerun()

metrics = get_performance_metrics()

if page == "Overview":
    st.header("Mission Status")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Trades", metrics['total_trades'])
    col2.metric("Win Rate", f"{metrics['win_rate']}%")
    col3.metric("Longs", metrics['long_count'])
    col4.metric("Shorts", metrics['short_count'])

    st.subheader("Recent Trades")
    df_trades = get_trades_df()
    if not df_trades.empty:
        st.dataframe(df_trades.head(20))
    else:
        st.info("No trades recorded yet.")

elif page == "Performance":
    st.header("Performance Analytics")

    df_trades = get_trades_df()

    if not df_trades.empty:
        # Simulate Equity Curve
        # We need to simulate PnL because it's not strictly stored as a value
        # Using Config defaults
        config = ConfigManager()
        tp_pct = config.get_take_profit_pct() or 0.04
        sl_pct = config.get_stop_loss_pct() or 0.02

        # Create a copy to avoid SettingWithCopyWarning
        df_sim = df_trades.copy()

        # Calculate simulated PnL%
        def calculate_pnl(row):
            if row['outcome'] == 'WIN':
                return tp_pct
            elif row['outcome'] == 'LOSS':
                return -sl_pct
            return 0.0

        df_sim['pnl_pct'] = df_sim.apply(calculate_pnl, axis=1)

        # Reverse to show chronological order if fetching DESC
        df_sim = df_sim.sort_values('timestamp')
        df_sim['cumulative_pnl'] = df_sim['pnl_pct'].cumsum()

        st.subheader("Simulated Equity Curve (Fixed Risk/Reward)")
        fig = px.line(df_sim, x='timestamp', y='cumulative_pnl', title="Cumulative PnL %")
        st.plotly_chart(fig, use_container_width=True)

        # Win Rate by Regime
        if 'market_regime' in df_sim.columns:
            st.subheader("Win Rate by Regime")
            # Filter for WIN/LOSS only
            df_closed = df_sim[df_sim['outcome'].isin(['WIN', 'LOSS'])]
            if not df_closed.empty:
                regime_stats = df_closed.groupby('market_regime')['outcome'].apply(lambda x: (x == 'WIN').mean()).reset_index()
                regime_stats.columns = ['Regime', 'Win Rate']
                fig_regime = px.bar(regime_stats, x='Regime', y='Win Rate', title="Win Rate by Market Regime")
                st.plotly_chart(fig_regime, use_container_width=True)
            else:
                st.info("No closed trades to analyze regimes.")

    else:
        st.info("No trades to analyze.")

elif page == "Market Data":
    st.header("Market Intelligence")

    # Get symbols from config or unique from DB
    config = ConfigManager()

    try:
        slugs = config.get_target_slugs()
    except:
        slugs = [config.get_target_slug()]

    symbol_slug = st.selectbox("Select Asset", slugs)
    
    # Map slug to symbol for DB query
    db_symbol = config.get_mexc_symbol(symbol_slug)
    
    df_market = get_market_data_df(db_symbol, limit=500)

    if not df_market.empty:
        st.subheader(f"Price Action: {db_symbol}")

        # Simple Price Chart
        fig = px.line(df_market, x=df_market.index, y='close', title=f"{db_symbol} Price")
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Raw Data")
        st.dataframe(df_market.tail(50))
    else:
        st.warning(f"No market data found for {db_symbol}.")

elif page == "Agent Intelligence":
    st.header("Cerebro Profundo: Agent Intelligence")

    config = ConfigManager()
    llm_config = config.get_llm_config()

    # 1. Active Roles
    st.subheader("Active Agent Roles")
    roles = llm_config.get('agent_roles', {})
    if roles:
        roles_df = pd.DataFrame.from_dict(roles, orient='index').reset_index()
        roles_df.columns = ['Role', 'Provider', 'Model']
        st.dataframe(roles_df, use_container_width=True)
    else:
        st.info("No specific agent roles configured.")

    # 2. Performance Leaderboard
    st.subheader("Agent Performance Leaderboard (Last 30 Days)")
    df_perf = get_llm_performance_metrics(lookback_days=30)

    if not df_perf.empty:
        # Sort and Format
        st.dataframe(df_perf, use_container_width=True)

        # 3. Visualization
        st.subheader("Score Comparison by Role")

        fig = px.bar(
            df_perf,
            x="role",
            y="score",
            color="model",
            barmode="group",
            hover_data=["win_rate", "max_drawdown", "total_trades"],
            title="Risk-Adjusted Score by Role & Model"
        )
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Risk Analysis: Max Drawdown")
        fig_risk = px.bar(
            df_perf,
            x="role",
            y="max_drawdown",
            color="model",
            barmode="group",
            title="Max Drawdown by Role & Model (Lower is Better, Negative Value)"
        )
        st.plotly_chart(fig_risk, use_container_width=True)

    else:
        st.info("No agent performance data available yet. Requires completed trades with LLM logs.")

    # 4. Active Strategy Parameters by Regime
    st.subheader("Active Strategy Parameters by Regime")

    # Define Hardcoded Defaults (Base Truth)
    # These match the default values in src/signals/technical.py and src/strategies/confluence.py
    DEFAULT_STRATEGY_PARAMS = {
        "rsi_len": 14,
        "sma_len": 50,
        "bband_len": 20,
        "confluence_n_signals": 2,
        "confluence_threshold": 0.7,
        "fng_aggression_factor": 0.1,
        "secondary_rsi_overbought": 70,
        "secondary_rsi_oversold": 30,
        # Default Logic Switches (from ConfluenceStrategy)
        "use_volatility_filter": 1,
        "use_abyssal_override": 1,
        "use_echo_signal": 1,
        "use_sentiment_frenzy": 1,
        "use_ecosystem_veto": 1,
        "use_timeframe_alignment": 1
    }

    # Fetch Configured Defaults from config.json
    strategy_config = config.get_strategy_config()
    base_params = strategy_config.get("params", {})

    regimes = ["Uptrend", "Downtrend", "Sideways"]
    opt_data = []

    for regime in regimes:
        # Start with Code Defaults
        current_params = DEFAULT_STRATEGY_PARAMS.copy()

        # Merge Config Defaults (overrides code defaults)
        current_params.update(base_params)

        # Merge Optimized Parameters (overrides config defaults)
        optimized = config.get_optimized_parameters(regime)
        if optimized:
            current_params.update(optimized)

        # Prepare row for display
        row = {"Regime": regime}

        # Extract stability score for special handling
        if '_stability_score' in current_params:
            row['Stability Score'] = current_params.pop('_stability_score')
        elif optimized and '_stability_score' in optimized:
             # In case it wasn't merged into params properly but exists in optimized dict
             row['Stability Score'] = optimized.get('_stability_score')
        else:
            row['Stability Score'] = "N/A"

        row.update(current_params)
        opt_data.append(row)

    if opt_data:
        df_opt = pd.DataFrame(opt_data)

        # Format Logic Switches for Display
        for col in df_opt.columns:
            if col in LOGIC_SWITCHES:
                # 1 -> ✅, 0 -> ❌
                df_opt[col] = df_opt[col].apply(lambda x: "✅" if x == 1 else "❌")

        # Move Regime to first column if possible (it is by construction of dict, but ensuring order)
        cols = ['Regime', 'Stability Score'] + [c for c in df_opt.columns if c not in ['Regime', 'Stability Score']]
        df_opt = df_opt[cols]

        st.dataframe(df_opt, use_container_width=True)

        # Visualization of Stability Score
        df_opt['Stability Score Numeric'] = pd.to_numeric(df_opt['Stability Score'], errors='coerce')

        # Check for low stability and alert
        check_stability_and_alert(df_opt)

        if not df_opt['Stability Score Numeric'].dropna().empty:
             fig_stab = px.bar(
                df_opt,
                x="Regime",
                y="Stability Score Numeric",
                title="Strategy Stability Score by Regime (Higher is Better)",
                color="Regime"
             )
             st.plotly_chart(fig_stab, use_container_width=True)
    else:
        st.info("No strategy parameters available.")

    # 5. Parameter Evolution
    st.markdown("---")
    st.subheader("Strategy Parameter Evolution")

    evo_regime = st.selectbox("Select Regime for Evolution", ["Uptrend", "Downtrend", "Sideways"], key="evo_regime")

    df_evo = get_strategy_parameter_history(regime=evo_regime)

    if not df_evo.empty:
        # Sort by datetime just in case
        df_evo = df_evo.sort_values('datetime')

        # Select numeric columns for plotting parameters (exclude metadata)
        # We explicitly exclude known non-parameter columns
        exclude_cols = ['id', 'timestamp', 'regime', 'parameters_json', 'datetime', 'score', '_stability_score', '_final_mutation_rate']
        # Also exclude columns that are not numeric
        numeric_cols = df_evo.select_dtypes(include=['number']).columns.tolist()

        # Split into Continuous Params and Logic Switches
        all_params = [c for c in numeric_cols if c not in exclude_cols]
        logic_cols = [c for c in all_params if c in LOGIC_SWITCHES]
        param_cols = [c for c in all_params if c not in LOGIC_SWITCHES]

        if param_cols:
             st.markdown(f"**Continuous Parameters over Time ({evo_regime})**")

             # 1. General Evolution Chart (All parameters)
             df_melted = df_evo.melt(id_vars=['datetime'], value_vars=param_cols, var_name='Parameter', value_name='Value')
             fig_evo = px.line(df_melted, x='datetime', y='Value', color='Parameter', title=f"Evolution of Numerical Parameters ({evo_regime})", markers=True)
             st.plotly_chart(fig_evo, use_container_width=True)

             # 2. Correlation with PnL (Dual Axis)
             st.markdown("### 📊 Correlation: Parameters vs PnL Impact")
             st.info("Analyze how parameter changes align with the system's profitability curve.")

             col_sel1, col_sel2 = st.columns([1, 3])
             with col_sel1:
                selected_param = st.selectbox("Select Parameter to Correlate", param_cols, key="pnl_param_corr")

             # Fetch PnL History
             # We fetch generally, but we could filter by timeframe if needed.
             # PnL is global, not per regime (unless we stored regime in PnL, which we do in trade_log, but for simplicity we look at global equity)
             df_pnl = get_cumulative_pnl_history()

             if not df_pnl.empty and selected_param:
                 fig_corr = create_parameter_pnl_correlation_chart(df_evo, df_pnl, selected_param, param_cols=param_cols)
                 st.plotly_chart(fig_corr, use_container_width=True)
             else:
                 st.warning("Not enough trade data to display PnL correlation.")

        if logic_cols:
            st.markdown(f"**Adaptive Logic Architecture ({evo_regime})**")
            fig_logic = create_logic_state_heatmap(df_evo, logic_cols)
            st.plotly_chart(fig_logic, use_container_width=True)

        # Categorical / Personality Evolution
        all_cols = df_evo.columns.tolist()
        cat_candidates = [c for c in all_cols if c not in numeric_cols and c not in exclude_cols]

        if cat_candidates:
             st.markdown(f"**Personality / Categorical Parameter Evolution ({evo_regime})**")
             for cat_col in cat_candidates:
                 fig_cat = create_categorical_scatter_chart(df_evo, cat_col)
                 st.plotly_chart(fig_cat, use_container_width=True)

        # Plot Stability Score Evolution
        if 'score' in df_evo.columns:
             st.markdown(f"**Optimization Score / Stability over Time ({evo_regime})**")
             fig_score = px.line(df_evo, x='datetime', y='score', title=f"Stability Score Evolution ({evo_regime})", markers=True)
             fig_score.update_traces(line_color='green')
             st.plotly_chart(fig_score, use_container_width=True)

        # Plot Mutation Rate Evolution
        if '_final_mutation_rate' in df_evo.columns:
             st.markdown(f"**Adaptive Mutation Rate Evolution ({evo_regime})**")
             fig_mut = create_mutation_rate_chart(df_evo)
             st.plotly_chart(fig_mut, use_container_width=True)

    else:
        st.info(f"No optimization history found for regime '{evo_regime}'.")

elif page == "System Health":
    st.header("System Health & Observability")

    df_metrics = get_system_metrics(limit=1000)

    if not df_metrics.empty:
        # 1. KPI Cards (Current Status)
        latest = df_metrics.iloc[-1]

        # Calculate Averages for Summary
        full_cycles = df_metrics[df_metrics['context'] == 'Full Cycle']
        avg_full_cycle_time = full_cycles['execution_time'].mean() if not full_cycles.empty else 0

        col1, col2, col3 = st.columns(3)
        col1.metric("Current CPU Usage", f"{latest['cpu_percent']:.1f}%")
        col2.metric("Current Memory", f"{latest['memory_mb']:.0f} MB")
        col3.metric("Avg Full Cycle Time", f"{avg_full_cycle_time:.2f} s")

        st.markdown("---")

        # 2. Resource Usage Chart (Dual Axis)
        st.subheader("Resource Usage Over Time")
        fig_res = make_subplots(specs=[[{"secondary_y": True}]])

        fig_res.add_trace(
            go.Scatter(x=df_metrics['datetime'], y=df_metrics['cpu_percent'], name="CPU %", line=dict(color='firebrick')),
            secondary_y=False
        )
        fig_res.add_trace(
            go.Scatter(x=df_metrics['datetime'], y=df_metrics['memory_mb'], name="Memory (MB)", line=dict(color='royalblue')),
            secondary_y=True
        )

        fig_res.update_layout(
            title_text="CPU vs Memory Usage",
            xaxis_title="Time",
            yaxis_title="CPU %",
            yaxis2_title="Memory (MB)"
        )
        st.plotly_chart(fig_res, use_container_width=True)

        # 3. Execution Time Chart
        st.subheader("Cycle Execution Duration")

        # We can color by context to distinguish Full Cycle from Asset Analysis
        fig_time = px.scatter(
            df_metrics,
            x='datetime',
            y='execution_time',
            color='context',
            title="Execution Time Distribution by Context",
            labels={'execution_time': 'Duration (seconds)', 'context': 'Operation Type'}
        )
        # Add a trendline if possible, but scatter is good for identifying outliers
        st.plotly_chart(fig_time, use_container_width=True)

        with st.expander("View Raw System Logs"):
            st.dataframe(df_metrics.sort_values('datetime', ascending=False), use_container_width=True)

    else:
        st.info("No system metrics available yet. Run the bot to generate telemetry.")

elif page == "Oracle":
    st.header("Tiburon Oracle: The Shark Speaks")
    st.info("Ask questions about the system state, recent trades, or market analysis.")

    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display chat messages from history on app rerun
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # React to user input
    if prompt := st.chat_input("Ask the Oracle..."):
        # Display user message in chat message container
        st.chat_message("user").markdown(prompt)
        # Add user message to chat history
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("assistant"):
            with st.spinner("The Shark is thinking..."):
                try:
                    oracle = TiburonOracle()
                    response = oracle.ask(prompt)
                    st.markdown(response)
                except Exception as e:
                    st.error(f"Error consulting Oracle: {e}")
                    response = f"Error: {e}"

        # Add assistant response to chat history
        st.session_state.messages.append({"role": "assistant", "content": response})
