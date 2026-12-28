"""Proof: try to catch the system cheating, then ask what its result can and cannot show."""

import numpy as np
import pandas as pd
import streamlit as st

from app import ui
from conviction import data, report
from conviction.controls import load_controls, load_recheck
from conviction.metrics import summarize
from conviction.research import LEAKS, decisions_that_saw_the_future, run_with_leak, scramble_future

PERIODS = {"Sealed test": "test", "Validation": "validation", "Development": "development", "Full run": "full run"}


@st.cache_data(max_entries=50, show_spinner="Replacing the future and running everything again")
def _check(_cfg, fingerprint: str, leak: str | None, day: pd.Timestamp) -> tuple[pd.DatetimeIndex, dict, int]:
    end = _cfg.periods["validation"][1]
    bars = data.load(_cfg.symbol, until=end)
    result = run_with_leak(bars, _cfg, leak)
    return (decisions_that_saw_the_future(bars, _cfg, leak, day), summarize(result, *_cfg.periods["development"]),
            len(result.daily.loc[:day]))


def _catch_it_cheating(cfg) -> None:
    st.subheader("Try to catch it cheating", anchor=False)
    st.markdown("A backtest cheats when a decision uses a price that did not exist yet. So pick a date. We replace every "
                "later price with random numbers and run everything again. An honest system makes **exactly the same decisions** up to "
                "that date. Then plant a bug and see whether the check notices.")
    first, last = cfg.periods["development"][0], cfg.periods["validation"][1]
    a, b = st.columns([1, 2])
    chosen = a.date_input("Replace every price after", pd.Timestamp(2021, 6, 30), key="proof_day",
                          min_value=(first + pd.offsets.Day(30)).date(), max_value=(last - pd.offsets.Day(30)).date())
    name = b.segmented_control("Bug to plant", list(LEAKS), default=next(iter(LEAKS)), key="proof_leak", required=True)
    bars = data.load(cfg.symbol, until=last)
    day = bars.index[bars.index <= pd.Timestamp(chosen)][-1]
    caught, metrics, sessions = _check(cfg, cfg.fingerprint, LEAKS[name], day)

    left, right = st.columns([1.7, 1], gap="large")
    with left:
        fig = ui.figure(300)
        shown = bars.loc[day - pd.offsets.Day(240):day + pd.offsets.Day(240), "close"]
        fig.add_scatter(x=shown.index, y=shown, name="Real price", mode="lines", line=dict(color=ui.FOR, width=2),
                        hovertemplate="$%{y:,.2f}")
        for move, label, color in ((0.5, "False future 1", ui.AGAINST), (-0.5, "False future 2", "#9b7be8")):
            false = scramble_future(bars, day, move)["close"].loc[day:shown.index[-1]]
            fig.add_scatter(x=false.index, y=false, name=label, mode="lines", line=dict(color=color, width=1.5),
                            hovertemplate="$%{y:,.2f}")
        fig.add_vline(x=day, line=dict(color=ui.TEXT, width=1.5, dash="6px,4px"))
        fig.update_yaxes(tickprefix="$", type="log", tickvals=[25 * 2**n for n in range(-6, 12)])
        ui.show(fig, "scramble")
    with right:
        ui.tiles([("Decisions checked", f"{sessions:,}", f"up to {day:%d %b %Y}"),
                  ("Changed", f"{len(caught)}", "must be 0")])
        ui.vic_says("caught" if len(caught) else "suspicious" if LEAKS[name] else "happy",
                    "Fine. I looked." if len(caught) else "You will not find anything." if LEAKS[name] else
                    "Nothing to hide. Plant a bug and see what happens.")
        if len(caught):
            st.error(f"**Caught.** The decision on {caught[0]:%d %B %Y} changed when only later prices changed.",
                     icon=":material/gpp_bad:")
        else:
            st.success("**Clean.** Not one earlier score, signal or order changed.", icon=":material/verified_user:")
        if LEAKS[name]:
            st.markdown(f"With this bug, development return reads **{metrics['total_return']:+.1%}** with a "
                        f"{metrics['win_rate']:.0%} win rate. " + (
                            "That looks entirely believable, which is why this check matters more than the return."
                            if metrics["total_return"] < 0.5 else "Results like this usually mean a bug."))
        st.caption("Uses development and validation data. The same check runs in the automated tests.")


def _luck(cfg, results: dict) -> None:
    st.subheader("Did it beat random timing?", anchor=False)
    st.markdown("We slid the conviction score along the calendar, so it kept its shape but lost its link to the market, and "
                f"traded it {results['draws']['placebo']:,} times with the same stops, sizing and costs. *Timing gain* is the return "
                "minus the return of holding the same average amount of stock.")
    period = PERIODS[st.segmented_control("Period", list(PERIODS), default="Sealed test", key="proof_period",
                                          required=True, label_visibility="collapsed")]
    luck = results["luck"][period]
    placebos = np.array(luck["placebos"])
    counts, edges = np.histogram(placebos, bins=40)
    fig = ui.figure(280, showlegend=False, hovermode="closest", bargap=0.08)
    fig.add_bar(x=(edges[:-1] + edges[1:]) / 2, y=counts, marker=dict(color=ui.QUIET, cornerradius=2),
                hovertemplate="%{y} random versions near %{x:.1%}<extra></extra>")
    fig.add_vline(x=luck["real"], line=dict(color=ui.FOR, width=2.5), annotation_text=f"Conviction {luck['real']:+.1%}",
                  annotation_position="top right" if luck["real"] < np.median(placebos) else "top left",
                  annotation_font_color=ui.TEXT)
    fig.update_xaxes(tickformat="+.0%", title="Timing gain")
    fig.update_yaxes(title="Random versions", range=[0, counts.max() * 1.25])
    ui.show(fig, "luck")
    verdict = ("That passes our 5% standard for evidence of better timing." if luck["p"] < 0.05 else
               "So this is **no reliable evidence of an edge**. It is not proof that there is none.")
    st.markdown(f"{(placebos >= luck['real']).mean():.0%} of the random versions did at least as well (p = {luck['p']:.2f}). "
                f"{verdict}")


def _planted(planted: dict) -> None:
    st.subheader("Could this backtest have seen an edge?", anchor=False)
    st.markdown("A test that never finds anything tells you nothing. So we planted an artificial edge of known strength, "
                "and counted how often the backtest noticed it.")
    fig = ui.figure(290, hovermode="x unified")
    for key, label, color in (("nine stocks", "Nine stocks, 8 years", ui.FOR), ("full run", "AAPL, 10 years", "#9b7be8"),
                              ("test", "AAPL, 2-year test", ui.AGAINST)):
        fig.add_scatter(x=planted["strengths"], y=planted["detected"][key], name=label, mode="lines+markers",
                        line=dict(color=color, width=2), marker=dict(size=8), hovertemplate="%{y:.0%}")
    ui.limit_line(fig, 0.8, "Usual standard, 80%")
    fig.update_xaxes(title="Strength of the planted edge (correlation with the next 20 days)")
    fig.update_yaxes(tickformat=".0%", range=[0, 1.05], title="Noticed")
    ui.show(fig, "power")
    st.markdown(report.power_verdict(planted))
    st.caption("Corrected figures. Our first count used a bar that was too low for nine stocks. The Retrospective in the Research "
               "Report shows both. A planted edge is artificial and steady, and a real one would not be.")


def _factors(results: dict, planted: dict) -> None:
    st.subheader("What nine stocks say", anchor=False)
    st.markdown(report.nine_stock_verdict(results, planted))
    st.markdown("Then one factor at a time: slide only that factor's score and compare. This uses about eight times "
                "as many trades as AAPL alone, and trading frequency stays similar.")
    ui.table(report.factor_controls(results))
    st.caption("Added: the real timing gain minus the median with that factor slid. With five factors tested, a factor counts "
               "as helping only below p = 0.01. Development and validation data only.")


def render() -> None:
    cfg = ui.settings()
    ui.header("Proof", "Any backtest can print a good number. This page tries to break ours.")
    _catch_it_cheating(cfg)
    results = load_controls(cfg)
    if results is None:
        st.info("The random-timing and planted-edge experiments describe the frozen strategy. Restore its settings to see them, or "
                "run `python -m conviction controls`.")
        return
    _luck(cfg, results)
    planted = load_recheck(cfg)
    _planted(planted)
    _factors(results, planted)
