"""Trade Journal: every closed trade, searchable, with the reasoning behind each entry."""

import pandas as pd
import streamlit as st

from app import ui
from conviction.config import FACTOR_NAMES
from conviction.decision import explain
from conviction.factors import FACTORS

REASONS = {"SIGNAL": "Conviction fell to the exit level", "STOP": "Stop loss", "STOP (gap)": "Stop loss, price gapped",
           "BREAKER": "Drawdown breaker"}


def render() -> None:
    cfg = ui.settings()
    result = ui.visible_result(cfg)
    ui.header("Trade Journal", "Every closed trade with its costs, result and the factor scores that triggered it.")
    trades = result.trades.copy()
    trades["reason"] = trades["exit_reason"].map(REASONS)
    trades["why"] = [explain(result.daily.loc[d], cfg) for d in trades["signal_date"]]

    a, b, c, d = st.columns([1.3, 1.3, 1, 1.6])
    names = ui.spans(cfg)
    period = a.selectbox("Period", list(names), index=len(names) - 1)
    reasons = b.multiselect("Exit reason", sorted(trades["reason"].unique()), placeholder="Any")
    outcome = c.selectbox("Outcome", ["Any", "Profit", "Loss"])
    query = d.text_input("Search", placeholder="A year, a factor, a reason")

    view = trades[trades["exit_date"].between(*names[period])]
    if reasons:
        view = view[view["reason"].isin(reasons)]
    if outcome != "Any":
        view = view[(view["net_pnl"] > 0) == (outcome == "Profit")]
    if query:
        text = view["signal_date"].astype(str) + " " + view["exit_date"].astype(str) + " " + view["reason"] + " " + view["why"]
        view = view[text.str.contains(query, case=False, regex=False)]
    if view.empty:
        st.info("No trades match these filters.")
        return

    table = pd.DataFrame({
        "Bought": view["entry_date"].dt.date, "Sold": view["exit_date"].dt.date, "Shares": view["shares"],
        "Buy price": view["entry_price"], "Sell price": view["exit_price"], "Stop": view["stop_price"],
        "Costs": view["commission"] + view["slippage"], "Profit": view["net_pnl"], "Return": view["return_pct"] * 100,
        "R": view["r_multiple"], "Conviction": view["conviction"], "Exit reason": view["reason"],
        **{f"{FACTORS[n].label} points": view[f"points_{n}"] for n in FACTOR_NAMES},
    })
    money = st.column_config.NumberColumn(format="dollar")
    points = st.column_config.NumberColumn(format="%+.1f")
    picked = st.dataframe(
        table, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
        column_config={"Buy price": money, "Sell price": money, "Stop": money, "Costs": money, "Profit": money,
                       "Return": st.column_config.NumberColumn(format="%+.1f%%"),
                       "R": st.column_config.NumberColumn(format="%+.2f"),
                       "Conviction": st.column_config.NumberColumn(format="%.1f"),
                       **{f"{FACTORS[n].label} points": points for n in FACTOR_NAMES}})
    total = view["net_pnl"].sum()
    st.caption(f"{len(view)} trades, net {'-' if total < 0 else ''}\\${abs(total):,.0f}. R is the result divided by the planned risk. "
               "Select a row to read its reasoning.")
    rows = picked.selection.rows
    if rows and rows[0] < len(view):
        trade = view.iloc[rows[0]]
        sold = result.daily.loc[:trade["exit_date"]].iloc[-2] if trade["exit_reason"] == "SIGNAL" else None
        text = f'<p class="reason"><b>Entry, decided {trade["signal_date"]:%d %b %Y}.</b> {trade["why"]}</p>'
        if sold is not None:
            text += f'<p class="reason" style="margin-top:.8rem"><b>Exit, decided {sold.name:%d %b %Y}.</b> {explain(sold, cfg)}</p>'
        st.html(f'<div class="panel">{text}</div>')
