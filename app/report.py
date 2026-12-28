"""Research Report: method, evidence and limits in one place."""

import json
import re

import pandas as pd
import streamlit as st

from app import ui
from conviction import data, report, seal
from conviction.config import FACTOR_NAMES
from conviction.factors import FACTORS


def _document(name: str) -> None:
    path = data.ROOT / "docs" / name
    if path.exists():
        # Links between documents only work in the repository, so keep their text and drop the target.
        text = re.sub(r"\[([^\]]+)\]\((?!http)[^)]+\)", r"\1", path.read_text(encoding="utf-8"))
        st.markdown(text.replace("$", "\\$"))
    else:
        st.info(f"docs/{name} has not been written yet.")


def _factors(cfg) -> None:
    for name in FACTOR_NAMES:
        factor = FACTORS[name]
        st.markdown(f"**{factor.label}**, {cfg.weights[name]:.0%} of the score. {factor.hypothesis}")
        st.code(factor.formula.format(**cfg.factors[name]), language=None)
    st.markdown("Each reading is divided by its own typical size over the past year and mapped to 0-100. 50 is neutral, "
                "84 is one typical-sized reading in favour, 16 is one against. The conviction score is the weighted average.")


def _evidence(cfg) -> None:
    tables = ui.research(cfg, cfg.fingerprint)
    st.markdown("**What each factor added.** Sharpe ratio of the full strategy minus the Sharpe ratio without the factor.")
    fig = ui.figure(290, hovermode="closest")
    for period, color in (("development", ui.QUIET), ("validation", "#9b7be8")):
        sharpe = tables[f"ablation_{period}"]["sharpe"]
        fig.add_bar(x=[FACTORS[n].label for n in FACTOR_NAMES], name=period.capitalize(),
                    y=[sharpe["full"] - sharpe[f"without {n}"] for n in FACTOR_NAMES],
                    marker=dict(color=color, cornerradius=3), hovertemplate="%{x}: %{y:+.2f}<extra>" + period + "</extra>")
    fig.add_hline(y=0, line=dict(color=ui.MUTED, width=1))
    ui.show(fig, "ablation")
    ui.table(report.factor_verdicts(tables))
    st.caption("Above zero, the strategy was better with the factor. There were 21 and 11 trades, so read these as hints."
               if seal.is_official(cfg) else "Above zero, the strategy was better with the factor.")
    for title, key, columns in (
            ("Without one factor, development", "ablation_development", report.ABLATION_COLUMNS),
            ("Without one factor, validation", "ablation_validation", report.ABLATION_COLUMNS),
            ("Nearby settings and higher costs", "robustness", report.ABLATION_COLUMNS),
            ("Same rules on other stocks", "peers", None), ("Market regimes", "regimes", None),
            ("Retuning the entry level every year", "walk_forward", None)):
        with st.expander(title):
            frame = tables[key]
            ui.table(report.pretty(frame[columns] if columns else frame))
    with st.expander("Overlap between factors"):
        ui.table(tables["correlation"].rename(index=lambda n: FACTORS[n].label, columns=lambda n: FACTORS[n].label).round(2))


def _data() -> None:
    record = json.loads((data.DATA_DIR / "PROVENANCE.json").read_text())
    st.markdown(f"**Source.** {record['source']}, retrieved {record['retrieved_at_utc'][:10]}. {record['adjustment']}.")
    ui.table(pd.DataFrame(record["files"]).T)


def render() -> None:
    cfg = ui.settings()
    ui.header("Research Report", "How the system works, what the evidence says and where it falls short.")
    summary, factors, evidence, full, why, source = st.tabs(
        ["Design and limits", "Factors", "Evidence", "Full backtest report", "Retrospective", "Data"], default=st.session_state.get("report_tab"))
    with summary:
        _document("ONE_PAGER.md")
    with factors:
        _factors(cfg)
    with evidence:
        if st.toggle("Load the ablation and robustness results", value=False, help="Runs about 40 backtests."):
            _evidence(cfg)
    with full:
        if not seal.is_official(cfg):
            st.warning("Your current settings differ from the frozen strategy. This report describes the frozen one.")
        _document("BACKTEST_REPORT.md")
    with why:
        _document("RETROSPECTIVE.md")
    with source:
        _data()
