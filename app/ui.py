"""Shared look, cached data access and chart helpers for every page."""

from __future__ import annotations

from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from conviction import data, report, seal
from conviction.benchmarks import benchmark_curves
from conviction.config import Config, load_config
from conviction.decision import BUY, HOLD
from conviction.engine import Result, run
from conviction.factors import FACTORS
from conviction.scoring import contributions

SURFACE, GRID, TEXT, MUTED = "#140c19", "#33263d", "#f5eff8", "#a99bb3"
FOR, AGAINST = "#4a9ff5", "#ea6883"  # ice blue supports owning the stock, rose argues against
FOR_TINT, AGAINST_TINT, QUIET = "rgba(74,159,245,.12)", "rgba(234,104,131,.12)", "#6d5c7a"
SERIES = {"Conviction": TEXT, "Same average exposure": "#9b7be8", "Moving-average rule": "#c98a2b",
          "Treasury bills": MUTED, "Buy and hold": "#2fa394"}

STYLE = """
<style>
.block-container {padding: 5.5rem 3.5rem 4rem; max-width: 1360px;}
h1, h2, h3 {letter-spacing: -0.02em;}
h3 {padding-top: 2.6rem !important;}
.lead {color: #a99bb3; font-size: 1.05rem; max-width: 70ch; margin: 0 0 .6rem;}
.hero {display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 400px), 1fr)); gap: .5rem 3.5rem; align-items: end;}
.hero .when {color: #a99bb3; font-size: 1rem; font-weight: 400; letter-spacing: 0; padding: 0; margin: 0;}
.hero .number {font-size: clamp(5rem, 10vw, 9rem); font-weight: 200; line-height: 1; letter-spacing: -0.05em; margin-left: -.05em;}
.hero .finding {font-size: 1.45rem; font-weight: 300; line-height: 1.4; margin: 0 0 1rem;}
.tiles {display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1.5rem 1.75rem; padding: .8rem 0;}
.tile {border-top: 1px solid #3a2a45; padding-top: .8rem;}
.tile .label, .tile .note {color: #a99bb3; font-size: .88rem;}
.tile .value {font-size: 2.1rem; font-weight: 300; line-height: 1.3; letter-spacing: -0.02em;}
.verdict {display: flex; align-items: baseline; gap: 1.4rem; flex-wrap: wrap;}
.verdict .score {font-size: 8.5rem; font-weight: 200; line-height: .95; letter-spacing: -0.05em;}
.verdict .word {font-size: 2.6rem; font-weight: 300;}
.scale {position: relative; height: 10px; border-radius: 5px; background: #2b1f34; margin: 1.5rem 0 2.5rem;}
.scale .fill {height: 10px; border-radius: 5px;}
.scale .mark {position: absolute; top: -5px; width: 2px; height: 20px; background: #f5eff8;}
.scale .name {position: absolute; top: 18px; color: #a99bb3; font-size: .85rem; white-space: nowrap; padding: 0 .5rem;}
.reason {font-size: 1.05rem; line-height: 1.6; margin: 0;}
.panel {background: #221629; border-radius: 14px; padding: 1.5rem 1.75rem;}
.balance .row {display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr) 3.6rem; gap: 1.25rem; align-items: center;
               padding: .8rem 0; border-top: 1px solid #2b1f34;}
.balance .name {font-weight: 500;}
.balance .saw {color: #a99bb3; font-size: .9rem;}
.balance .track {position: relative; height: 10px;}
.balance .middle {position: absolute; left: 50%; top: -9px; width: 1px; height: 28px; background: #6d5c7a;}
.balance .bar {position: absolute; top: 0; height: 10px;}
.balance .points {text-align: right; font-size: 1.3rem; font-weight: 300; font-variant-numeric: tabular-nums;}
.status {font-size: .88rem; color: #a99bb3; border-top: 1px solid #33263d; margin-top: 3rem; padding-top: 1rem;}
.status b {color: #f5eff8; font-weight: 500;}
[data-testid="stMarkdownContainer"] table {display: block; overflow-x: auto; max-width: 100%;}
.dot {display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: .5rem;}
.vic {display: block; width: 100%; height: auto; aspect-ratio: 1;}
.vic-row {display: flex; align-items: center; gap: 1.1rem;}
.vic-row picture {flex: 0 0 auto;}
.vic-row p {margin: 0; font-size: 1.05rem; line-height: 1.5; max-width: 62ch;}
.intro .brand {color: #4a9ff5; font-weight: 500; margin: 0 0 .5rem;}
.intro h1 {font-size: clamp(2.6rem, 4.9vw, 4.6rem); font-weight: 300; line-height: 1.05; letter-spacing: -0.04em; padding: 0; margin: 0 0 .8rem;}
.intro p {color: #cfc3d8; font-size: 1.2rem; line-height: 1.5; margin: 0; max-width: 46ch;}
.st-key-vic_hero .vic {max-width: 270px; margin: -1.5rem auto;}
.st-key-result_head h3 {padding-top: .6rem !important;}
.findings {display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1.5rem 2.5rem;}
.findings div {border-top: 1px solid #3a2a45; padding-top: .8rem; line-height: 1.5; color: #cfc3d8;}
.findings b {display: block; font-size: 1.9rem; font-weight: 300; color: #f5eff8; letter-spacing: -0.02em;}
@media (max-width: 640px) {
  .st-key-vic_hero .vic {max-width: 170px; margin: -1rem auto;}
  .hero .vic-row {flex-direction: column; align-items: flex-start;}
  .hero .finding {font-size: 1.2rem;}
  .vic-row picture .vic {max-width: 100px;}
  .vic-row {gap: .7rem;}
  .block-container {padding: 4.5rem 1.1rem 3rem;}
  .balance .row {grid-template-columns: minmax(0, 1fr) 3.4rem; gap: .5rem 1rem;}
  .balance .track {grid-row: 2; grid-column: 1 / -1; margin: .5rem 0;}
  .verdict .score {font-size: 6.5rem;}
}
</style>
"""


def apply_style() -> None:
    st.html(STYLE)


# ---------- data ----------

# Capped, because visitors to a public copy can create endless settings in the Factor Lab.
@st.cache_data(max_entries=50, show_spinner="Running the backtest")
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


@st.cache_data(show_spinner="Running the strategy at higher risk")
def risk_tables(_cfg: Config, fingerprint: str) -> dict[str, pd.DataFrame]:
    return report.risk_tables(_cfg)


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


def hero(when: str, number: str, finding: str, mood: str) -> None:
    st.html(f'<div class="hero"><div><p class="when">{escape(when)}</p><div class="number">{escape(number)}</div></div>'
            f'<div class="vic-row">{vic_image(mood, 130)}<p class="finding">{escape(finding)}</p></div></div>')


def vic_image(mood: str, size: int | None = None) -> str:
    """Vic, rendered from the demo film's own model. Still for anyone who asks for reduced motion."""
    width = f' style="width:{size}px"' if size else ""
    return (f'<picture><source media="(prefers-reduced-motion: reduce)" srcset="app/static/vic/{mood}-still.webp">'
            f'<img class="vic"{width} src="app/static/vic/{mood}.webp" width="420" height="420" alt="Vic looks {mood}"></picture>')


def vic_says(mood: str, text: str, size: int = 120) -> None:
    st.html(f'<div class="vic-row">{vic_image(mood, size)}<p>{escape(text)}</p></div>')


def verdict(day: pd.Series, cfg: Config) -> None:
    """Score, signal and where the score sits between the exit and entry levels."""
    score, rules = day["conviction"], cfg.decision
    color = FOR if day["signal"] in (BUY, HOLD) else AGAINST
    # The exit label sits left of its mark and the entry label right of it, so they never collide.
    marks = "".join(f'<div class="mark" style="left:{v:g}%"></div><div class="name" style="{side}">{n} {v:g}</div>'
                    for v, n, side in ((rules.exit_threshold, "sell", f"right:{100 - rules.exit_threshold:g}%"),
                                       (rules.entry_threshold, "buy", f"left:{rules.entry_threshold:g}%")))
    st.html(f'<div class="verdict"><span class="score">{score:.0f}</span><span class="word" style="color:{color}">'
            f'{day["signal"].capitalize()}</span></div><div class="scale"><div class="fill" '
            f'style="width:{score:.1f}%;background:{color}"></div>{marks}</div>')


def balance(day: pd.Series, cfg: Config) -> None:
    """The five factors pulling for and against, in points around a neutral score of 50."""
    rows = ""
    for name, points in contributions(day, cfg).items():
        factor, width = FACTORS[name], min(abs(points) / (50 * max(cfg.weights.values())), 1) * 50
        seen = factor.reading(day[f"raw_{name}"], cfg.factors[name])
        place = (f"left:50%;background:{FOR};border-radius:0 5px 5px 0" if points >= 0 else
                 f"right:50%;background:{AGAINST};border-radius:5px 0 0 5px")
        rows += (f'<div class="row"><div><div class="name">{factor.label}</div>'
                 f'<div class="saw">{escape(seen[0].upper() + seen[1:])}</div></div><div class="track">'
                 f'<div class="middle"></div><div class="bar" style="width:{width:.1f}%;{place}"></div></div>'
                 f'<div class="points">{points:+.1f}</div></div>')
    st.html(f'<div class="balance">{rows}</div>')


def status(only_if_changed: bool = False) -> None:
    """Whether the settings on screen are the frozen ones: under every page, and above it when they differ."""
    cfg = settings()
    if only_if_changed and seal.is_official(cfg):
        return
    if seal.is_official(cfg):
        dot, title, note = FOR, "Frozen strategy", "Settings match the version used for the sealed test."
    else:
        changed = ", ".join(seal.mismatches(cfg)) or "final test not run"
        dot, title, note = AGAINST, "Test period hidden", f"Differs from the frozen strategy: {changed}."
    st.html(f'<div class="status"><span class="dot" style="background:{dot}"></span><b>{title}.</b> '
            f'{escape(note)} {cfg.symbol}, daily bars. Simulated trades only, no real money.</div>')


def figure(height: int, **layout) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=28, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=MUTED, size=13, family="'Inter Tight', 'Segoe UI', sans-serif"), hovermode="x unified", bargap=0.35,
        hoverlabel=dict(bgcolor="#221629", bordercolor=GRID, font=dict(color=TEXT)),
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
