"""Indian Stock Analyzer — Streamlit Dashboard."""
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd

from data_fetcher import get_stock_history, get_stock_info, get_multiple_stocks_info
from analyzer import add_all_technicals, analyze_stock, score_fundamentals
from ai_analyzer import generate_ai_analysis
from config import NIFTY_50_SAMPLE

# ── Page Config ─────────────────────────────────────────────────────
st.set_page_config(
    page_title="Indian Stock Analyzer",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Indian Stock Analyzer")
st.caption("NSE/BSE Stock Analysis with AI — Technical + Fundamental")

# ── Sidebar ─────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Settings")
    symbol = st.text_input("Stock Symbol (NSE)", value="RELIANCE").upper().strip()
    lookback = st.selectbox("History Period", [90, 180, 365, 730], index=2, format_func=lambda x: f"{x} days")
    show_technicals = st.checkbox("Show Technical Indicators", value=True)
    use_ai = st.checkbox("AI Analysis (requires API key)", value=False)

    st.divider()
    st.header("Quick Pick")
    quick_pick = st.selectbox("Select from Nifty 50", [""] + NIFTY_50_SAMPLE)
    if quick_pick:
        symbol = quick_pick

# ── Main Content ────────────────────────────────────────────────────
if symbol:
    try:
        with st.spinner(f"Fetching data for {symbol}..."):
            history = get_stock_history(symbol, days=lookback)
            info = get_stock_info(symbol)

        if history.empty:
            st.error(f"No data found for {symbol}. Check if the symbol is valid on NSE/BSE.")
            st.stop()

        # Run analysis
        analysis = analyze_stock(symbol, history, info)
        tech_df = analysis["technical_data"]

        # ── Header Metrics ──────────────────────────────────────────
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("Price", f"₹{analysis['current_price']:,.2f}")
        with col2:
            signal = analysis["technical_signal"]["signal"]
            color_map = {"BUY": "green", "SELL": "red", "HOLD": "orange"}
            st.metric("Signal", signal)
        with col3:
            st.metric("Fundamental Score", f"{analysis['fundamental_scores']['overall']:.0f}/100")
        with col4:
            st.metric("P/E Ratio", f"{analysis['pe_ratio']:.1f}")
        with col5:
            st.metric("52W Position", f"{analysis['52w_position_pct']}%")

        st.divider()

        # ── Tabs ────────────────────────────────────────────────────
        tab_chart, tab_fundamental, tab_analysis, tab_screener = st.tabs(
            ["Price Chart", "Fundamentals", "AI Analysis", "Screener"]
        )

        # ── TAB 1: Price Chart ──────────────────────────────────────
        with tab_chart:
            fig = make_subplots(
                rows=3, cols=1,
                shared_xaxes=True,
                vertical_spacing=0.05,
                row_heights=[0.6, 0.2, 0.2],
                subplot_titles=("Price & Moving Averages", "Volume", "RSI"),
            )

            # Candlestick
            fig.add_trace(
                go.Candlestick(
                    x=tech_df["Date"],
                    open=tech_df["Open"],
                    high=tech_df["High"],
                    low=tech_df["Low"],
                    close=tech_df["Close"],
                    name="OHLC",
                ),
                row=1, col=1,
            )

            if show_technicals:
                # Moving averages
                for sma_col in ["SMA_20", "SMA_50", "SMA_200"]:
                    if sma_col in tech_df.columns:
                        fig.add_trace(
                            go.Scatter(
                                x=tech_df["Date"], y=tech_df[sma_col],
                                name=sma_col, line=dict(width=1),
                            ),
                            row=1, col=1,
                        )

                # Bollinger Bands
                if "BB_Upper" in tech_df.columns:
                    fig.add_trace(
                        go.Scatter(
                            x=tech_df["Date"], y=tech_df["BB_Upper"],
                            name="BB Upper", line=dict(width=1, dash="dash", color="gray"),
                        ),
                        row=1, col=1,
                    )
                    fig.add_trace(
                        go.Scatter(
                            x=tech_df["Date"], y=tech_df["BB_Lower"],
                            name="BB Lower", line=dict(width=1, dash="dash", color="gray"),
                            fill="tonexty", fillcolor="rgba(128,128,128,0.1)",
                        ),
                        row=1, col=1,
                    )

            # Volume
            colors = ["green" if c >= o else "red" for c, o in zip(tech_df["Close"], tech_df["Open"])]
            fig.add_trace(
                go.Bar(x=tech_df["Date"], y=tech_df["Volume"], name="Volume", marker_color=colors),
                row=2, col=1,
            )

            # RSI
            if "RSI" in tech_df.columns:
                fig.add_trace(
                    go.Scatter(x=tech_df["Date"], y=tech_df["RSI"], name="RSI", line=dict(color="purple")),
                    row=3, col=1,
                )
                fig.add_hline(y=70, line_dash="dash", line_color="red", row=3, col=1)
                fig.add_hline(y=30, line_dash="dash", line_color="green", row=3, col=1)

            fig.update_layout(
                height=700,
                xaxis_rangeslider_visible=False,
                template="plotly_dark",
                showlegend=True,
                legend=dict(orientation="h", yanchor="bottom", y=1.02),
            )
            st.plotly_chart(fig, use_container_width=True)

            # Technical signals summary
            st.subheader("Technical Signals")
            for reason in analysis["technical_signal"]["reasons"]:
                if "Bullish" in reason:
                    st.success(reason)
                elif "Bearish" in reason:
                    st.error(reason)
                else:
                    st.info(reason)

        # ── TAB 2: Fundamentals ─────────────────────────────────────
        with tab_fundamental:
            col1, col2 = st.columns(2)

            with col1:
                st.subheader("Company Info")
                st.write(f"**Name:** {info.get('name', symbol)}")
                st.write(f"**Sector:** {info.get('sector', 'N/A')}")
                st.write(f"**Industry:** {info.get('industry', 'N/A')}")
                st.write(f"**Market Cap:** ₹{analysis['market_cap_cr']:,.0f} Cr")

                st.subheader("Key Ratios")
                ratios_df = pd.DataFrame({
                    "Metric": ["P/E Ratio", "P/B Ratio", "ROE", "Debt/Equity",
                               "Profit Margin", "Dividend Yield"],
                    "Value": [
                        f"{info.get('pe_ratio', 0):.2f}",
                        f"{info.get('pb_ratio', 0):.2f}",
                        f"{(info.get('roe', 0) or 0) * 100:.1f}%",
                        f"{info.get('debt_to_equity', 0):.2f}",
                        f"{(info.get('profit_margin', 0) or 0) * 100:.1f}%",
                        f"{(info.get('dividend_yield', 0) or 0) * 100:.2f}%",
                    ],
                })
                st.dataframe(ratios_df, hide_index=True, use_container_width=True)

            with col2:
                st.subheader("Fundamental Scores")
                scores = analysis["fundamental_scores"]
                score_df = pd.DataFrame({
                    "Parameter": ["P/E", "ROE", "Debt", "Margin", "Promoter Holdings", "OVERALL"],
                    "Score": [
                        scores["pe_score"],
                        scores["roe_score"],
                        scores["debt_score"],
                        scores["margin_score"],
                        scores["promoter_score"],
                        round(scores["overall"]),
                    ],
                })
                st.dataframe(score_df, hide_index=True, use_container_width=True)

                # Score bar chart
                fig_scores = go.Figure(go.Bar(
                    x=score_df["Parameter"],
                    y=score_df["Score"],
                    marker_color=["#1f77b4", "#2ca02c", "#ff7f0e", "#d62728", "#9467bd", "#17becf"],
                ))
                fig_scores.update_layout(
                    title="Fundamental Scores",
                    yaxis_range=[0, 100],
                    template="plotly_dark",
                    height=350,
                )
                st.plotly_chart(fig_scores, use_container_width=True)

            # Holdings
            st.subheader("Shareholding")
            holdings_col1, holdings_col2 = st.columns(2)
            with holdings_col1:
                promoter = (info.get("promoter_holdings", 0) or 0) * 100
                institutional = (info.get("institutional_holdings", 0) or 0) * 100
                public = max(0, 100 - promoter - institutional)
                fig_pie = go.Figure(go.Pie(
                    labels=["Promoters", "Institutions", "Public"],
                    values=[promoter, institutional, public],
                    hole=0.4,
                ))
                fig_pie.update_layout(title="Shareholding Pattern", template="plotly_dark", height=350)
                st.plotly_chart(fig_pie, use_container_width=True)

        # ── TAB 3: AI Analysis ──────────────────────────────────────
        with tab_analysis:
            if use_ai:
                with st.spinner("Generating AI analysis..."):
                    report = generate_ai_analysis(analysis)
                st.markdown(report)
            else:
                report = generate_ai_analysis(analysis)  # Uses fallback
                st.markdown(report)
                st.info("Enable 'AI Analysis' in sidebar and set ANTHROPIC_API_KEY in .env for Claude-powered insights.")

        # ── TAB 4: Screener ─────────────────────────────────────────
        with tab_screener:
            st.subheader("Nifty 50 Quick Screener")
            if st.button("Load Nifty 50 Stocks"):
                with st.spinner("Fetching data for Nifty 50 stocks (this may take a minute)..."):
                    stocks_df = get_multiple_stocks_info()
                if not stocks_df.empty:
                    # Add scores
                    scores_list = []
                    for _, row in stocks_df.iterrows():
                        s = score_fundamentals(row.to_dict())
                        scores_list.append(s["overall"])
                    stocks_df["score"] = scores_list
                    stocks_df = stocks_df.sort_values("score", ascending=False)

                    display_cols = ["symbol", "name", "sector", "current_price",
                                    "pe_ratio", "roe", "debt_to_equity", "market_cap", "score"]
                    available_cols = [c for c in display_cols if c in stocks_df.columns]
                    st.dataframe(stocks_df[available_cols], hide_index=True, use_container_width=True)
                else:
                    st.warning("Could not fetch stock data. NSE may be rate-limiting requests.")

    except Exception as e:
        st.error(f"Error: {e}")
        st.info("If you're seeing connection errors, NSE may be rate-limiting. Try again in a few seconds.")

else:
    st.info("Enter a stock symbol in the sidebar to begin analysis.")

# ── Footer ──────────────────────────────────────────────────────────
st.divider()
st.caption("Disclaimer: This tool is for educational and informational purposes only. Not financial advice. Always do your own research before investing.")
