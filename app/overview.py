"""Overview: how the strategy did, against what, and what it thinks now."""

import streamlit as st

from app import ui
from conviction import report
from conviction.decision import explain
from conviction.metrics import drawdown, period_returns, summarize


def render() -> None:
    cfg = ui.settings()
    result = ui.visible_result(cfg)
    ui.header("Conviction", "Five factors, one score from 0 to 100, and a written reason for every decision. "
                            f"Tested on {cfg.symbol} with one period kept sealed until the strategy was frozen.")
    name, span = ui.period_picker(cfg, "overview_period")
    m = summarize(result, *span)
    curves = ui.curves(cfg, cfg.fingerprint, *span)
    gain = {k: c.iloc[-1] / c.iloc[0] - 1 for k, c in curves.items()}

    beat = [k for k in ("Same average exposure", "Treasury bills") if gain["Conviction"] > gain[k]]
    verdict = {2: "It beat both holding the same average exposure and Treasury bills.",
               1: f"It beat {beat[0].lower() if beat else ''} but not the other fair benchmark.",
               0: "It did not beat holding the same average exposure, or Treasury bills."}[len(beat)]
    ui.tiles([
        ("Total return", f"{m['total_return']:+.2%}", f"{gain['Same average exposure']:+.2%} at same exposure"),
        ("Maximum drawdown", f"{m['max_drawdown']:.2%}", f"limit {cfg.risk.max_drawdown:.0%}"),
        ("Sharpe ratio", report.show(m["sharpe"], "{:.2f}"), "zero risk-free rate"),
        ("Win rate", report.show(m["win_rate"], "{:.0%}"), f"{m['trades']:.0f} closed trades"),
        ("Months on target", f"{m['months_on_target']} of {m['months']}", f"target {cfg.monthly_target:.1%} a month"),
        ("Average exposure", f"{m['average_exposure']:.1%}", f"in market {m['exposure_time']:.0%} of days"),
    ])
    st.markdown(f"**{name}, {span[0]:%b %Y} to {span[1]:%b %Y}.** {verdict}")

    st.subheader("Portfolio value", anchor=False)
    include_hold = st.toggle("Include buy and hold", help="It is fully invested, so it dwarfs the other lines.")
    fig = ui.figure(360)
    for label, curve in curves.items():
        if label == "Buy and hold" and not include_hold:
            continue
        fig.add_scatter(x=curve.index, y=curve, name=label, mode="lines",
                        line=dict(color=ui.SERIES[label], width=2.5 if label == "Conviction" else 1.75),
                        hovertemplate="$%{y:,.0f}")
    fig.update_yaxes(tickprefix="$", tickformat=",.0f")
    ui.show(fig, "equity")

    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Drawdown", anchor=False)
        fig = ui.figure(240, showlegend=False)
        fall = drawdown(curves["Conviction"])
        fig.add_scatter(x=fall.index, y=fall, mode="lines", fill="tozeroy", line=dict(color=ui.AGAINST, width=2),
                        fillcolor="rgba(201,133,0,.12)", hovertemplate="%{y:.2%}")
        fig.update_yaxes(tickformat=".1%")
        ui.show(fig, "drawdown")
    with right:
        st.subheader("Monthly return against target", anchor=False)
        months = period_returns(curves["Conviction"], "M")
        fig = ui.figure(240, showlegend=False)
        fig.add_bar(x=months.index.to_timestamp(), y=months, hovertemplate="%{x|%b %Y}: %{y:+.2%}<extra></extra>",
                    marker=dict(color=[ui.FOR if v >= cfg.monthly_target else "#5b656b" for v in months], cornerradius=3))
        ui.limit_line(fig, cfg.monthly_target, f"Target {cfg.monthly_target:.1%}")
        fig.update_layout(hovermode="closest")
        fig.update_yaxes(tickformat=".1%")
        ui.show(fig, "months")
        st.caption("Green months reached the target.")

    st.subheader("Latest decision in the data", anchor=False)
    today = result.daily.iloc[-1]
    st.html(f'<div class="panel"><p class="reason"><b>{today.name:%d %b %Y}.</b> {explain(today, cfg)}</p></div>')

    with st.expander("Benchmark table"):
        ui.table(report.pretty(report.benchmark_table(curves)))
        st.caption("Same average exposure holds the strategy's average stock allocation every day. It ignores costs "
                   "and uses hindsight, but it is the fair test of whether the timing added anything.")
    with st.expander("All metrics by period"):
        ui.table(report.pretty(report.period_metrics(result)[list(report.METRICS)]).T)
