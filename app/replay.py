"""Decision Replay: stand on any past date, see only what was known, then reveal the rest."""

from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app import ui
from conviction.config import FACTOR_NAMES
from conviction.decision import BUY, ENTER, HOLD, explain
from conviction.factors import FACTORS
from conviction.scoring import contributions

HISTORY, FUTURE = 120, 60  # sessions drawn before and after the chosen date


def _candles(bars: pd.DataFrame, height: int = 430) -> go.Figure:
    fig = ui.figure(height, showlegend=False)
    fig.add_candlestick(x=bars.index, open=bars["open"], high=bars["high"], low=bars["low"], close=bars["close"],
                        increasing=dict(line=dict(color=ui.FOR, width=1), fillcolor=ui.FOR),
                        decreasing=dict(line=dict(color=ui.AGAINST, width=1), fillcolor=ui.AGAINST), name="")
    fig.update_xaxes(rangeslider_visible=False, rangebreaks=[dict(bounds=["sat", "mon"])])
    fig.update_yaxes(tickprefix="$")
    return fig


def _choose_day(daily: pd.DataFrame, default: pd.Timestamp) -> pd.Timestamp:
    """Date picker, session stepping and shortcuts to days where something happened."""
    days = daily.index
    if "replay_day" not in st.session_state or st.session_state.replay_day not in days:
        st.session_state.replay_day = default

    def step(sessions: int) -> None:
        position = days.get_loc(st.session_state.replay_day) + sessions
        st.session_state.replay_day = days[min(max(position, 0), len(days) - 1)]

    def pick() -> None:
        # A weekend or holiday moves back to the last session before it.
        position = days.searchsorted(pd.Timestamp(st.session_state.replay_input), side="right") - 1
        st.session_state.replay_day = days[max(position, 0)]

    def jump() -> None:
        if st.session_state.replay_jump is not None:
            st.session_state.replay_day = st.session_state.replay_jump
            st.session_state.replay_jump = None

    notable = daily[(daily["order"] != "NONE") | daily["event"].str.startswith(("STOP", "BREAKER"))]
    names = {d: f"{d:%d %b %Y}: " + ("buy order placed" if row["order"] == ENTER else "sell order placed"
             if row["order"] == "EXIT" else "stop loss hit") for d, row in notable.iterrows()}

    st.session_state.replay_input = st.session_state.replay_day.date()
    date, back, forward, shortcut = st.columns([2, 1.1, 1.1, 3.2], vertical_alignment="bottom")
    date.date_input("Date", key="replay_input", on_change=pick, min_value=days[0].date(), max_value=days[-1].date())
    back.button("Previous", icon=":material/chevron_left:", on_click=step, args=(-1,), width="stretch")
    forward.button("Next", icon=":material/chevron_right:", on_click=step, args=(1,), width="stretch")
    shortcut.selectbox("Jump to a key decision", list(names)[::-1], index=None, key="replay_jump", on_change=jump,
                       format_func=names.get, placeholder="Orders and stops")
    return st.session_state.replay_day


def _decision_panel(today: pd.Series, cfg) -> None:
    score, rules = today["conviction"], cfg.decision
    # The exit label sits left of its mark and the entry label right of it, so they never collide.
    marks = "".join(f'<div class="mark" style="left:{v}%"></div><div class="name" style="{side}">{n} {v:g}</div>'
                    for v, n, side in ((rules.exit_threshold, "exit", f"right:{100 - rules.exit_threshold}%"),
                                       (rules.entry_threshold, "entry", f"left:{rules.entry_threshold}%")))
    color = ui.FOR if today["signal"] in (BUY, HOLD) else ui.AGAINST
    st.html(f'''<div class="panel"><div class="signal"><div><span class="dot" style="background:{color}"></span>
        <span class="word">{today["signal"].capitalize()}</span></div><div class="score">{score:.0f}</div></div>
        <div class="scale"><div class="fill" style="width:{score}%;background:{color}"></div>{marks}</div>
        <p class="reason">{escape(explain(today, cfg))}</p></div>''')


def _factor_table(today: pd.Series, cfg) -> None:
    points = contributions(today, cfg)
    rows = ""
    for name in FACTOR_NAMES:
        score, factor = today[f"score_{name}"], FACTORS[name]
        reading = factor.reading(today[f"raw_{name}"], cfg.factors[name])
        rows += (f'<tr><td>{factor.label}</td><td class="reading">{escape(reading[0].upper() + reading[1:])}</td>'
                 f'<td class="num">{today[f"raw_{name}"]:+.3f}</td>'
                 f'<td class="meter"><span class="bar"><span style="width:{score}%;background:{ui.FOR if score >= 50 else ui.AGAINST}">'
                 f'</span></span>{score:.0f}</td><td class="num">{cfg.weights[name]:.0%}</td>'
                 f'<td class="num">{points[name]:+.1f}</td></tr>')
    st.html(f'''<div style="overflow-x:auto"><table class="factors"><tr><th>Factor</th><th>What it saw</th>
        <th class="num">Raw value</th><th>Score</th><th class="num">Weight</th><th class="num">Points</th></tr>{rows}
        <tr><td>Conviction</td><td class="reading">Neutral 50 plus the points above</td><td></td><td></td><td></td>
        <td class="num">{today["conviction"]:.1f}</td></tr></table></div>''')


def _waterfall(today: pd.Series, cfg) -> None:
    points = contributions(today, cfg)
    fig = ui.figure(270, showlegend=False, hovermode="closest")
    fig.add_waterfall(
        x=["Neutral", *[n.capitalize() for n in points], "Conviction"], y=[50, *points.values(), 0],
        measure=["absolute", *["relative"] * len(points), "total"], connector=dict(line=dict(color=ui.GRID, width=1)),
        increasing_marker_color=ui.FOR, decreasing_marker_color=ui.AGAINST, totals_marker_color="#5b656b",
        text=["50", *[f"{v:+.1f}" for v in points.values()], f"{today['conviction']:.1f}"], textposition="outside",
        textfont=dict(color=ui.TEXT), hovertemplate="%{x}: %{text}<extra></extra>")
    levels = [50, today["conviction"], *(50 + pd.Series(points).cumsum())]
    fig.update_yaxes(range=[max(0, min(levels) - 12), min(108, max(levels) + 12)])
    ui.show(fig, "waterfall")


def _risk_plan(today: pd.Series, cfg) -> None:
    if today["order"] == ENTER:
        ui.tiles([
            ("Planned size", f"{today['planned_shares']:,.0f} shares",
             f"{today['planned_shares'] * today['close'] / today['equity']:.1%} of equity"),
            ("Planned stop", f"${today['planned_stop']:,.2f}",
             f"{today['planned_stop'] / today['close'] - 1:.1%} from the close"),
            ("Planned risk", f"${today['planned_risk']:,.0f}", f"{today['planned_risk'] / today['equity']:.2%} of equity"),
            ("Size limited by", today["size_limit"].capitalize(), f"cap {cfg.risk.max_position:.0%} of equity"),
        ])
    elif today["shares"] > 0:
        ui.tiles([
            ("Position held", f"{today['shares']:,.0f} shares", f"{today['exposure']:.1%} of equity"),
            ("Stop loss", f"${today['stop_price']:,.2f}", f"{today['stop_price'] / today['close'] - 1:.1%} from the close"),
            ("Portfolio value", f"${today['equity']:,.0f}", f"{today['drawdown']:.1%} from its peak"),
        ])
    else:
        ui.tiles([("Position held", "None", "all in cash"),
                  ("Portfolio value", f"${today['equity']:,.0f}", f"{today['drawdown']:.1%} from its peak")])
    restrictions = [f"New entries blocked by: {today['blocked_by']}."] if today["blocked_by"] else []
    restrictions.append(f"Drawdown breaker: {-today['drawdown']:.1%} used of the {cfg.risk.max_drawdown:.0%} limit.")
    st.caption(" ".join(restrictions))


def _reveal(day: pd.Timestamp, today: pd.Series, result) -> None:
    daily = result.daily
    st.subheader("What happened next", anchor=False)
    # The key contains the date, so moving to another day hides the future again.
    if not st.toggle("Reveal the future", key=f"reveal_{day:%Y%m%d}"):
        st.caption("Hidden. No later price has been sent to this page.")
        return
    later = daily.loc[day:].iloc[1:FUTURE + 1]
    if later.empty:
        st.info("This is the last session in the data.")
        return
    fig = _candles(pd.concat([daily.loc[:day].iloc[-40:], later]), 380)
    fig.add_vline(x=day, line=dict(color=ui.TEXT, width=1.5, dash="6px,4px"), annotation_text="Decision",
                  annotation_position="top left", annotation_font_color=ui.TEXT)
    trades = result.trades
    if today["order"] == ENTER:
        trade = trades[trades["signal_date"] == day]
    else:
        trade = trades[(trades["entry_date"] <= day) & (trades["exit_date"] > day)]
    if len(trade):
        t = trade.iloc[0]
        for when, price, word in ((t["entry_date"], t["entry_price"], "Bought"), (t["exit_date"], t["exit_price"], "Sold")):
            if fig.data[0].x[0] <= when <= later.index[-1]:
                fig.add_scatter(x=[when], y=[price], mode="markers+text", text=[word], textposition="top center",
                                textfont=dict(color=ui.TEXT), hovertemplate=f"{word} at ${price:,.2f}<extra></extra>",
                                marker=dict(size=11, color=ui.TEXT, line=dict(color=ui.SURFACE, width=2)))
    ui.show(fig, "future")
    move = later["close"].iloc[-1] / today["close"] - 1
    text = f"Over the next {len(later)} sessions the stock moved {move:+.1%}."
    if len(trade):
        text += (f" This trade closed on {t['exit_date']:%d %b %Y} ({t['exit_reason'].lower()}) for "
                 f"{'a profit' if t['net_pnl'] > 0 else 'a loss'} of \\${abs(t['net_pnl']):,.0f}, or "
                 f"{t['r_multiple']:+.2f} times the planned risk.")
    elif today["order"] == ENTER or today["shares"] > 0:
        text += " The position was still open at the end of the data."
    st.markdown(text)


def render() -> None:
    cfg = ui.settings()
    result = ui.visible_result(cfg)
    ui.header("Decision Replay", "Pick any past session and see the decision exactly as it was made at that close. "
                                 "Later prices stay hidden until you ask for them.")
    # Start on the most recent completed trade, so there is a future to reveal.
    trades = result.trades
    day = _choose_day(result.daily, trades["signal_date"].iloc[-1] if len(trades) else result.daily.index[-1])
    known = result.daily.loc[:day]
    today = known.iloc[-1]

    left, right = st.columns([1.55, 1], gap="large")
    with left:
        fig = _candles(known.iloc[-HISTORY:])
        stop = today["stop_price"] if today["shares"] > 0 else today["planned_stop"]
        if pd.notna(stop):
            ui.limit_line(fig, stop, f"{'Stop' if today['shares'] > 0 else 'Planned stop'} ${stop:,.2f}")
        ui.show(fig, "known")
        st.caption(f"{HISTORY} sessions up to {day:%A, %d %B %Y}. Close ${today['close']:,.2f}.")
    with right:
        _decision_panel(today, cfg)

    st.subheader("Why the score is what it is", anchor=False)
    left, right = st.columns([1.9, 1], gap="medium")
    with left:
        _factor_table(today, cfg)
    with right:
        _waterfall(today, cfg)
    st.subheader("Position and risk", anchor=False)
    _risk_plan(today, cfg)
    _reveal(day, today, result)
