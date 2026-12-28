"""Overview: how the strategy did, against what, and what it thinks now."""

import pandas as pd
import streamlit as st

from app import ui
from conviction import data, report, seal
from conviction.controls import load_controls
from conviction.decision import explain
from conviction.metrics import drawdown, period_returns, summarize
from conviction.research import with_cash_interest
from conviction.retrospective import decompose, trades_inside


def _finding(cfg, name: str, gain: dict[str, float], trades: int) -> str:
    """The result in words, worked out from the numbers on the page."""
    beaten = gain["Conviction"] > gain["Same average exposure"]
    text = (f"Holding the same average amount of {cfg.symbol} made {gain['Same average exposure']:+.2%}, "
            f"so Vic {'did better' if beaten else 'did worse'}.")
    controls = load_controls(cfg)
    if controls:
        luck = controls["luck"][name.lower().removeprefix("sealed ")]
        as_good = sum(p >= luck["real"] for p in luck["placebos"])
        text += f" {as_good:,} of {len(luck['placebos']):,} randomly timed versions did at least as well."
        if luck["p"] >= 0.05:
            text += f" With {trades} closed trades, that is no reliable evidence of an edge, and no proof that there is none."
    return text


DEMO = data.ROOT / "demo" / "conviction_demo_competition.mp4"
EXAMPLE = pd.Timestamp("2026-11-30")  # the decision shown in the demo video


def _player() -> None:
    st.video(str(DEMO))
    st.caption("75 seconds, with an AI-generated voice. Captions are in the picture.")


@st.dialog("Meet Vic", width="large")
def _watch() -> None:
    _player()  # read and sent only once this dialog is open


def video() -> None:
    """The demo at its own address, /video, so that it can be linked to."""
    ui.header("Meet Vic", "The Conviction demo. Five factors, one honest score, simulated trades only.")
    _player()
    if st.button("Try it yourself", type="primary", icon=":material/arrow_forward:"):
        st.switch_page(st.session_state.pages["overview"])


def _replay(days: pd.DatetimeIndex) -> None:
    if EXAMPLE in days:
        st.session_state.replay_day = EXAMPLE
    st.switch_page(st.session_state.pages["replay"])


def _intro(cfg, days: pd.DatetimeIndex) -> None:
    words, vic = st.columns([1.9, 1], gap="large", vertical_alignment="center")
    with words:
        st.html('<div class="intro"><p class="brand">Meet Vic. He is our trading system.</p><h1>Can Vic beat the market?</h1>'
                "<p>Five factors. Ten years of Apple prices. One system that shows you every decision, and where it went wrong.</p></div>")
        with st.container(horizontal=True):
            if st.button("Replay a decision", type="primary", icon=":material/history:"):
                _replay(days)
            if st.button("Try to catch Vic cheating", icon=":material/search:"):
                st.switch_page(st.session_state.pages["proof"])
            if DEMO.exists() and st.button("Watch the demo", icon=":material/play_circle:"):
                _watch()
    with vic, st.container(key="vic_hero"):
        st.html(ui.vic_image("curious"))


def _went_wrong(cfg, result) -> None:
    """Three findings from the retrospective, computed from the same ledger."""
    span = cfg.periods["test"]
    found = decompose(result, data.load(cfg.symbol), span)
    trades = trades_inside(result, span)["inside"]
    st.subheader("Where did Vic go wrong?", anchor=False)
    st.caption("Retrospective: worked out after the test result was known. Nothing was changed because of it.")
    st.html(f'''<div class="findings"><div><b>{found["cash"]:.0%}</b>of the account sat in cash, on average.</div>
<div><b>{found["missed"]:+.1%}</b>is what Apple gained while Vic was out. While he held it, it gained {found["held"]:+.1%}.</div>
<div><b>1 trade</b>decides the sign. Without his best one, a profit of ${trades.sum():,.0f} becomes a loss of
${trades.max() - trades.sum():,.0f}.</div></div>''')
    if st.button("See what we learned", icon=":material/description:"):
        st.session_state.report_tab = "Retrospective"
        st.switch_page(st.session_state.pages["report"])


def render() -> None:
    cfg = ui.settings()
    result = ui.visible_result(cfg)
    _intro(cfg, result.daily.index)
    with st.container(key="result_head"):
        st.subheader("The result", anchor=False)
    name, span = ui.period_picker(cfg, "overview_period")
    m = summarize(result, *span)
    curves = ui.curves(cfg, cfg.fingerprint, *span)
    gain = {k: c.iloc[-1] / c.iloc[0] - 1 for k, c in curves.items()}
    ui.hero(f"{name}, {span[0]:%B %Y} to {span[1]:%B %Y}, {cfg.symbol}", f"{m['total_return']:+.2%}",
            _finding(cfg, name, gain, m["trades"]), "embarrassed" if gain["Conviction"] <= gain["Same average exposure"] else "happy")
    interest = with_cash_interest(result, data.load(data.TBILL, until=span[1])["close"], span)

    include_hold = st.toggle("Include buy and hold", help="It is fully invested, so it dwarfs the other lines.")
    fig = ui.figure(400)
    for label, curve in curves.items():
        if label == "Buy and hold" and not include_hold:
            continue
        fig.add_scatter(x=curve.index, y=curve, name=f"{label} {gain[label]:+.1%}", mode="lines",
                        line=dict(color=ui.SERIES[label], width=3 if label == "Conviction" else 1.6),
                        hovertemplate="$%{y:,.0f}")
    fig.update_yaxes(tickprefix="$", tickformat=",.0f")
    ui.show(fig, "equity")
    ui.tiles([
        ("Worst drawdown", f"{m['max_drawdown']:.2%}", f"limit {cfg.risk.max_drawdown:.0%}"),
        ("Win rate", report.show(m["win_rate"], "{:.0%}"), f"{m['trades']:.0f} closed trades"),
        ("Months on target", f"{m['months_on_target']} of {m['months']}", f"target {cfg.monthly_target:.1%} a month"),
        ("Average exposure", f"{m['average_exposure']:.1%}", f"in the market {m['exposure_time']:.0%} of days"),
        ("Sharpe ratio", report.show(m["sharpe"], "{:.2f}"), "zero risk-free rate"),
    ])
    st.caption(f"Idle cash earns nothing in our simulation. Had it earned the Treasury bill rate, the return would have been "
               f"{interest:+.2%}, against {gain['Treasury bills']:+.2%} for holding only bills.")

    if seal.is_official(cfg) and name == "Sealed test":
        _went_wrong(cfg, result)

    today = result.daily.iloc[-1]
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        st.subheader("What Vic thinks now", anchor=False)
        ui.verdict(today, cfg)
        st.html(f'<p class="reason">{explain(today, cfg)} <span style="color:{ui.MUTED}">As of {today.name:%d %B %Y}.</span></p>')
    with right:
        st.subheader("Five opinions, one score", anchor=False)
        ui.balance(today, cfg)

    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Drawdown", anchor=False)
        fig = ui.figure(240, showlegend=False)
        fall = drawdown(curves["Conviction"])
        fig.add_scatter(x=fall.index, y=fall, mode="lines", fill="tozeroy", line=dict(color=ui.AGAINST, width=2),
                        fillcolor=ui.AGAINST_TINT, hovertemplate="%{y:.2%}")
        fig.update_yaxes(tickformat=".1%")
        ui.show(fig, "drawdown")
    with right:
        st.subheader("Monthly return against target", anchor=False)
        months = period_returns(curves["Conviction"], "M")
        fig = ui.figure(240, showlegend=False)
        fig.add_bar(x=months.index.to_timestamp(), y=months, hovertemplate="%{x|%b %Y}: %{y:+.2%}<extra></extra>",
                    marker=dict(color=[ui.FOR if v >= cfg.monthly_target else ui.QUIET for v in months], cornerradius=3))
        ui.limit_line(fig, cfg.monthly_target, f"Target {cfg.monthly_target:.1%}")
        fig.update_layout(hovermode="closest")
        fig.update_yaxes(tickformat=".1%")
        ui.show(fig, "months")
        st.caption("Blue months reached the target.")

    with st.expander("Benchmark table"):
        ui.table(report.pretty(report.benchmark_table(curves)))
        st.caption("Same average exposure holds the strategy's average stock allocation every day. It isolates "
                   "timing, but strictly: it pays no costs and uses hindsight.")
    with st.expander("All metrics by period"):
        ui.table(report.pretty(report.period_metrics(result)[list(report.METRICS)]).T)
