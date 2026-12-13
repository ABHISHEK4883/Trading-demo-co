import streamlit as st
import pandas as pd
from datetime import datetime, time
from scanner import scan_universe, fetch_history, analyze_symbol
from risk import build_trade_plan, validate_plan
from paper import init_db, get_trades, record_trade, close_trade, get_open_trades, get_summary

st.set_page_config(page_title="AI Intraday Agent", page_icon="📈", layout="wide")
init_db()
st.title("📈 AI Intraday Trading Agent")
st.caption("Version 1 · NSE cash equities · Paper trading only · Free Yahoo Finance data")

st.warning("Paper trading only. This app does not connect to Groww or place real orders. Yahoo Finance data may be delayed, incomplete, or unavailable; verify prices independently.")

with st.sidebar:
    st.header("Settings")
    capital = st.number_input("Trading capital (₹)", min_value=1000, max_value=10000, value=9000, step=500)
    risk_per_trade = st.number_input("Risk per trade (₹)", min_value=10, max_value=100, value=50, step=5)
    daily_loss_limit = st.number_input("Daily loss limit (₹)", min_value=20, max_value=300, value=100, step=10)
    max_positions = st.number_input("Max open positions", min_value=1, max_value=3, value=1)
    interval = st.selectbox("Candle interval", ["5m", "15m"], index=0)
    st.caption("Free data availability varies. 5-minute history is typically limited to recent sessions.")

default_symbols = "RELIANCE,TCS,INFY,HDFCBANK,ICICIBANK,SBIN,ITC,LT,AXISBANK,BAJFINANCE,TATAMOTORS,MARUTI,SUNPHARMA,TITAN,NTPC"
symbols_text = st.text_input("NSE watchlist (comma-separated)", value=default_symbols)
symbols = [s.strip().upper().replace(".NS","") for s in symbols_text.split(",") if s.strip()]
universe = [s + ".NS" for s in symbols]

summary = get_summary()
c1,c2,c3,c4 = st.columns(4)
c1.metric("Paper trades today", summary["today_count"])
c2.metric("Today's realized P&L", f"₹{summary['today_pnl']:.2f}")
c3.metric("Open positions", len(get_open_trades()))
c4.metric("All-time realized P&L", f"₹{summary['all_pnl']:.2f}")

tab1, tab2, tab3, tab4 = st.tabs(["🔎 Stock Scanner", "✅ Trade Approval", "📒 Paper Portfolio", "📊 Trade Journal"])

with tab1:
    st.subheader("Scan watchlist")
    if st.button("Run market scan", type="primary", use_container_width=True):
        if not symbols:
            st.error("Add at least one NSE symbol.")
        else:
            with st.spinner("Downloading recent market candles and calculating indicators..."):
                results = scan_universe(universe, interval=interval)
            if results.empty:
                st.error("No data returned. Try again during market hours or reduce the watchlist.")
            else:
                st.session_state["scan_results"] = results
                st.success(f"Scan completed: {len(results)} symbols returned.")
    results = st.session_state.get("scan_results")
    if results is not None and not results.empty:
        view = results.copy()
        for col in ["close","vwap","ema9","ema21","rsi","volume_ratio"]:
            if col in view: view[col] = view[col].round(2)
        st.dataframe(view, use_container_width=True, hide_index=True)
        st.caption("Candidate = trend/VWAP/momentum conditions align. It is a screening result, not a buy recommendation.")

with tab2:
    st.subheader("Review and approve a paper trade")
    st.write("Choose a scanned symbol. The app calculates a hypothetical entry, stop-loss, target and quantity.")
    results = st.session_state.get("scan_results")
    candidates = []
    if results is not None and not results.empty:
        candidates = results.loc[results["signal"].isin(["LONG CANDIDATE","SHORT CANDIDATE"]), "symbol"].tolist()
    selected = st.selectbox("Symbol", candidates if candidates else symbols)
    side = st.radio("Direction", ["LONG"], horizontal=True)
    if st.button("Generate trade proposal", use_container_width=True):
        hist = fetch_history(selected + ".NS", interval=interval)
        analysis = analyze_symbol(selected, hist)
        if analysis is None:
            st.error("Could not retrieve enough candles for this symbol.")
        else:
            plan = build_trade_plan(
                symbol=selected, side=side, entry=float(analysis["close"]),
                capital=float(capital), risk_rupees=float(risk_per_trade)
            )
            st.session_state["trade_plan"] = plan
            st.session_state["plan_analysis"] = analysis
    plan = st.session_state.get("trade_plan")
    if plan:
        st.divider()
        st.markdown(f"### {plan['symbol']} · {plan['side']}")
        a,b,c,d = st.columns(4)
        a.metric("Entry", f"₹{plan['entry']:.2f}")
        b.metric("Stop-loss", f"₹{plan['stop']:.2f}")
        c.metric("Target", f"₹{plan['target']:.2f}")
        d.metric("Quantity", str(plan["quantity"]))
        st.write(f"Estimated capital required: ₹{plan['capital_required']:.2f}")
        st.write(f"Maximum planned risk: ₹{plan['planned_risk']:.2f} (before charges/slippage)")
        st.write(f"Risk/reward: 1:{plan['rr']:.1f}")
        st.info("This is a simulated order. Approval records it in the local paper-trading journal only.")
        open_trades = get_open_trades()
        daily_pnl = get_summary()["today_pnl"]
        valid, reason = validate_plan(plan, capital, daily_loss_limit, daily_pnl, len(open_trades), max_positions)
        if not valid:
            st.error(reason)
        else:
            if st.button("Approve PAPER trade", type="primary", use_container_width=True):
                record_trade(plan)
                st.success("Paper trade recorded. No real order was sent.")
                st.session_state.pop("trade_plan", None)
                st.rerun()

with tab3:
    st.subheader("Open paper positions")
    opened = get_open_trades()
    if opened:
        st.dataframe(pd.DataFrame(opened), use_container_width=True, hide_index=True)
        for trade in opened:
            with st.expander(f"{trade['symbol']} · {trade['side']} · {trade['quantity']} shares"):
                exit_price = st.number_input(f"Simulated exit price for {trade['symbol']} (₹)", min_value=0.01, value=float(trade["entry"]), key=f"exit_{trade['id']}")
                if st.button(f"Close paper position · {trade['symbol']}", key=f"close_{trade['id']}"):
                    close_trade(trade["id"], exit_price)
                    st.success("Paper position closed.")
                    st.rerun()
    else:
        st.info("No open paper positions.")
    st.caption("For version 1, exits are entered manually. No background price monitoring or automatic square-off is running.")

with tab4:
    st.subheader("Completed and open trades")
    trades = get_trades()
    if trades:
        st.dataframe(pd.DataFrame(trades), use_container_width=True, hide_index=True)
    else:
        st.info("Your trade journal is empty.")

st.divider()
st.caption("Educational software prototype. Not investment advice. No guaranteed returns. Free data can be delayed and is not suitable for unattended execution.")
