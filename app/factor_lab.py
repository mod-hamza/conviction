"""Factor Lab: change the strategy and rerun it, on development data only."""

import pandas as pd
import streamlit as st

from app import ui
from conviction import report
from conviction.config import FACTOR_NAMES
from conviction.factors import FACTORS
from conviction.metrics import summarize
from conviction.research import scaled_costs

COMPARED = ["total_return", "max_drawdown", "sharpe", "trades", "win_rate", "average_exposure", "costs", "stops"]


def _explain(before, after, m0: dict, m1: dict) -> str:
    """Plain comparison of the two runs, computed from their trade ledgers."""
    if before.config.raw == after.config.raw:
        return "Both lines are the same for now. Move a control on the left to compare."
    old, new = set(before.trades["signal_date"]), set(after.trades["signal_date"])
    if old == new and m0["net_profit"] == m1["net_profit"]:
        return "These changes did not alter a single trade."
    text = f"{len(old & new)} entries are the same, {len(old - new)} disappeared and {len(new - old)} are new."
    shift = m1["average_exposure"] - m0["average_exposure"]
    if abs(shift) >= 0.005:
        text += (f" The new version holds {'more' if shift > 0 else 'less'} stock on average "
                 f"({m1['average_exposure']:.1%} against {m0['average_exposure']:.1%}), so part of the change in "
                 "return is simply a change in market exposure.")
    if min(m0["trades"], m1["trades"]) < 30:
        text += " With this few trades, one or two of them can decide which version looks better."
    return text


def render() -> None:
    base = ui.settings()
    span = base.periods["development"]
    ui.header("Factor Lab", "Switch factors off, move weights and rerun. This is exploration on development data "
                            f"({span[0]:%Y} to {span[1]:%Y}) and never touches validation or the sealed test.")
    left, right = st.columns([1, 2.1], gap="large")
    with left:
        if st.button("Reset to current settings", icon=":material/restart_alt:"):
            for key in [k for k in st.session_state if str(k).startswith("lab_")]:
                del st.session_state[key]
        st.subheader("Factor weights", anchor=False)
        changes = {}
        for name in FACTOR_NAMES:
            on = st.toggle(FACTORS[name].label, value=True, key=f"lab_on_{name}", help=FACTORS[name].hypothesis)
            weight = st.slider(f"{FACTORS[name].label} weight", 0, 50, int(base.weights_raw[name]), 5,
                               key=f"lab_w_{name}", disabled=not on, label_visibility="collapsed")
            changes[f"factors.{name}.weight"] = weight if on else 0
        st.subheader("Rules", anchor=False)
        changes["decision.entry_threshold"] = st.slider(
            "Entry level", 51, 90, int(base.decision.entry_threshold), key="lab_entry")
        changes["decision.exit_threshold"] = st.slider(
            "Exit level", 10, 50, int(base.decision.exit_threshold), key="lab_exit")
        changes["risk.stop_atr_multiple"] = st.slider(
            "Stop distance (ATR)", 0.5, 5.0, float(base.risk.stop_atr_multiple), 0.5, key="lab_stop")
        multiple = st.slider("Trading costs, times normal", 0.0, 10.0, 1.0, 0.5, key="lab_costs")
    if not any(changes[f"factors.{n}.weight"] for n in FACTOR_NAMES):
        right.warning("Turn on at least one factor to run the backtest.")
        return
    changed = scaled_costs(base.override(**changes), multiple)
    before, after = ui.development_result(base), ui.development_result(changed)
    m0, m1 = summarize(before, *span), summarize(after, *span)
    with right:
        fig = ui.figure(330)
        for label, run, color in (("Current settings", before, "#8a9299"), ("Your version", after, ui.FOR)):
            fig.add_scatter(x=run.daily.index, y=run.daily["equity"], name=label, mode="lines",
                            line=dict(color=color, width=2), hovertemplate="$%{y:,.0f}")
        fig.update_yaxes(tickprefix="$", tickformat=",.0f")
        ui.show(fig, "lab")
        st.markdown(_explain(before, after, m0, m1))
        rows = {}
        for key in COMPARED:
            label, template = report.METRICS[key]
            rows[label] = {"Current settings": report.show(m0[key], template),
                           "Your version": report.show(m1[key], template),
                           "Change": report.show(m1[key] - m0[key], template if "+" in template
                                                 else template.replace("{:", "{:+"))}
        ui.table(pd.DataFrame(rows).T)
        st.caption("Exploratory. The official result is the sealed test on the Overview page, and nothing here "
                   "changes it. Trying many versions and keeping the best one is how backtests fool people.")
