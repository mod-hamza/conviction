"""Shared look, cached data access and chart helpers for every page."""

from __future__ import annotations

from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from conviction import data, report, seal
from conviction.benchmarks import benchmark_curves
from conviction.config import Config, load_config
from conviction.engine import Result, run

SURFACE, GRID, TEXT, MUTED = "#14181b", "#262c30", "#e8eaeb", "#98a1a7"
FOR, AGAINST = "#199e70", "#c98500"  # emerald supports owning the stock, amber argues against
SERIES = {"Conviction": FOR, "Same average exposure": AGAINST, "Moving-average rule": "#3987e5",
          "Treasury bills": "#8a9299", "Buy and hold": "#d55181"}

STYLE = """
<style>
.block-container {padding: 2.6rem 2.5rem 4rem; max-width: 1400px;}
h1 {font-size: 1.75rem !important; font-weight: 600 !important; letter-spacing: -0.01em; padding-bottom: 0 !important;}
h3 {font-size: 1.05rem !important; font-weight: 600 !important; padding-top: 1.1rem !important;}
.lead {color: #98a1a7; font-size: .97rem; max-width: 74ch; margin: 0 0 .4rem;}
.tiles {display: grid; grid-template-columns: repeat(auto-fit, minmax(135px, 1fr)); gap: 1px; background: #262c30;
        border: 1px solid #262c30; border-radius: 6px; overflow: hidden;}
.tile {background: #14181b; padding: .8rem 1rem .85rem;}
.tile .label {color: #98a1a7; font-size: .8rem;}
.tile .value {color: #e8eaeb; font-size: 1.45rem; font-weight: 600; line-height: 1.35;}
.tile .note {color: #98a1a7; font-size: .78rem;}
.panel {background: #14181b; border: 1px solid #262c30; border-radius: 6px; padding: 1.1rem 1.25rem;}
.signal {display: flex; align-items: baseline; justify-content: space-between; gap: 1rem;}
.signal .word {font-size: 1.6rem; font-weight: 600;}
.signal .score {font-size: 3rem; font-weight: 600; line-height: 1;}
.scale {position: relative; height: 8px; border-radius: 4px; background: #262c30; margin: 1.1rem 0 1.9rem;}
.scale .fill {position: absolute; height: 8px; border-radius: 4px; background: #199e70;}
.scale .mark {position: absolute; top: -4px; width: 2px; height: 16px; background: #e8eaeb;}
.scale .name {position: absolute; top: 15px; color: #98a1a7; font-size: .76rem; white-space: nowrap;}
.reason {font-size: .95rem; line-height: 1.55; margin: 0;}
.factors {width: 100%; border-collapse: collapse; font-size: .9rem;}
.factors th {text-align: left; color: #98a1a7; font-weight: 400; font-size: .8rem; white-space: nowrap; padding: .45rem .7rem; border-bottom: 1px solid #262c30;}
.factors td {padding: .6rem .7rem; border-bottom: 1px solid #1d2326; vertical-align: middle;}
.factors .num {text-align: right; font-variant-numeric: tabular-nums;}
.factors .reading {color: #98a1a7;}
.factors .meter {white-space: nowrap;}
.bar {display: inline-block; width: 64px; height: 6px; border-radius: 3px; background: #262c30; margin-right: .6rem; vertical-align: middle;}
.bar span {display: block; height: 6px; border-radius: 3px;}
.status {font-size: .82rem; color: #98a1a7; line-height: 1.5; border-top: 1px solid #262c30; padding-top: .8rem;}
.status b {color: #e8eaeb; font-weight: 600;}
.dot {display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: .4rem;}
</style>
"""


def apply_style() -> None:
    st.html(STYLE)


# ---------- data ----------

@st.cache_data(show_spinner="Running the backtest")
def _visible(_cfg: Config, fingerprint: str, until: pd.Timestamp) -> Result:
    return run(data.load(_cfg.symbol, until=until), _cfg)


def visible_result(cfg: Config) -> Result:
    """The backtest as far as the seal allows for these settings."""
    return _visible(cfg, cfg.fingerprint, seal.last_visible_date(cfg))


def development_result(cfg: Config) -> Result:
    """Exploration never sees anything after the development period."""
    return _visible(cfg, cfg.fingerprint, cfg.periods["development"][1])


@st.cache_data(show_spinner=False)
def curves(_cfg: Config, fingerprint: str, start: pd.Timestamp, end: pd.Timestamp) -> dict[str, pd.Series]:
    result = _visible(_cfg, fingerprint, end)
    return benchmark_curves(data.load(_cfg.symbol, until=end), data.load(data.TBILL, until=end)["close"],
                            result, (start, end))


@st.cache_data(show_spinner="Running ablation and robustness checks (about 10 seconds)")
def research(_cfg: Config, fingerprint: str) -> dict:
    return report.research_tables(_cfg)


def settings() -> Config:
    try:
        return load_config()
    except (ValueError, KeyError, TypeError) as error:
        st.error(f"config/strategy.yaml is not valid. {error}")
        st.stop()


def spans(cfg: Config) -> dict[str, tuple[pd.Timestamp, pd.Timestamp]]:
    """Periods this configuration may see, newest first, then the whole run."""
    last = seal.last_visible_date(cfg)
    names = {"test": "Sealed test", "validation": "Validation", "development": "Development"}
    visible = {label: cfg.periods[key] for key, label in names.items() if cfg.periods[key][1] <= last}
    return visible | {"Full run": (cfg.periods["development"][0], last)}


def period_picker(cfg: Config, key: str) -> tuple[str, tuple[pd.Timestamp, pd.Timestamp]]:
    options = spans(cfg)
    choice = st.segmented_control("Period", list(options), default=next(iter(options)), key=key,
                                  required=True, label_visibility="collapsed")
    return choice, options[choice]


# ---------- pieces ----------

def header(title: str, lead: str) -> None:
    st.title(title, anchor=False)
    st.html(f'<p class="lead">{escape(lead)}</p>')


def tiles(items: list[tuple[str, str, str]]) -> None:
    """(label, value, note) figures in one row."""
    cells = "".join(f'<div class="tile"><div class="label">{escape(a)}</div><div class="value">{escape(b)}</div>'
                    f'<div class="note">{escape(c)}</div></div>' for a, b, c in items)
    st.html(f'<div class="tiles">{cells}</div>')


def sidebar_status() -> None:
    cfg = settings()
    if seal.is_official(cfg):
        dot, title, note = FOR, "Frozen strategy", "Settings match the version used for the sealed test."
    else:
        changed = ", ".join(seal.mismatches(cfg)) or "final test not run"
        dot, title, note = AGAINST, "Test period hidden", f"Differs from the frozen strategy: {changed}."
    st.sidebar.html(f'<div class="status"><span class="dot" style="background:{dot}"></span><b>{title}</b><br>'
                    f'{escape(note)}<br><br>{cfg.symbol}, daily bars. Simulated trades only, no real money.</div>')


def figure(height: int, **layout) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=28, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=MUTED, size=12, family="Source Sans, sans-serif"), hovermode="x unified", bargap=0.35,
        hoverlabel=dict(bgcolor="#1d2326", bordercolor=GRID, font=dict(color=TEXT)),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, font=dict(color=TEXT)),
    )
    fig.update_xaxes(gridcolor=GRID, showgrid=False, zeroline=False, linecolor=GRID, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True)
    fig.update_layout(**layout)
    return fig


def limit_line(fig: go.Figure, y: float, label: str, position: str = "top left") -> None:
    fig.add_hline(y=y, line=dict(color=MUTED, width=1.5, dash="6px,4px"), annotation_text=label,
                  annotation_position=position, annotation_font_color=TEXT)


def show(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, width="stretch", theme=None, key=key, config={"displayModeBar": False})


def table(frame: pd.DataFrame) -> None:
    st.dataframe(frame, width="stretch")
