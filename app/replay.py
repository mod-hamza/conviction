"""Decision Replay: stand on any past date, see only what was known, then reveal the rest."""

from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app import ui
from conviction.config import FACTOR_NAMES
from conviction.counterfactual import describe_flips
from conviction.decision import BUY, ENTER, SELL, explain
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


def _numbers(today: pd.Series, cfg) -> pd.DataFrame:
    """The arithmetic behind the score, for anyone who wants to check it."""
    points = contributions(today, cfg)
    return pd.DataFrame({FACTORS[n].label: {
        "Raw value": f"{today[f'raw_{n}']:+.3f}", "Score": f"{today[f'score_{n}']:.1f}", "Weight": f"{cfg.weights[n]:.0%}",
        "Points": f"{points[n]:+.1f}"} for n in FACTOR_NAMES}).T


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
    later = daily.loc[day:].iloc[1:FUTURE + 1]
    if later.empty:
        st.info("This is the last session in the data.")
        return
    # The keys contain the date, so moving to another day hides the future again.
    guess = st.segmented_control(f"Your turn. Where will the price be {len(later)} sessions later?", ["Higher", "Lower"],
                                 key=f"guess_{day:%Y%m%d}")
    if not st.toggle("Reveal the future", key=f"reveal_{day:%Y%m%d}"):
        st.caption("Hidden. No later price has been sent to this page.")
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
                fig.add_scatter(x=[when], y=[price], mode="markers+text", text=[f"  {word}"], textposition="middle right",
                                textfont=dict(color=ui.TEXT), hovertemplate=f"{word} at ${price:,.2f}<extra></extra>",
                                marker=dict(size=11, color=ui.TEXT, line=dict(color=ui.SURFACE, width=2)))
    ui.show(fig, "future")
    move = later["close"].iloc[-1] / today["close"] - 1
    text = f"Over the next {len(later)} sessions the stock moved {move:+.1%}."
    if guess:
        text = f"**You said {guess.lower()}, and you were {'right' if (move > 0) == (guess == 'Higher') else 'wrong'}.** " + text
    if len(trade):
        text += (f" This trade closed on {t['exit_date']:%d %b %Y} ({t['exit_reason'].lower()}) for "
                 f"{'a profit' if t['net_pnl'] > 0 else 'a loss'} of \\${abs(t['net_pnl']):,.0f}, or "
                 f"{t['r_multiple']:+.2f} times the planned risk.")
    elif today["order"] == ENTER or today["shares"] > 0:
        text += " The position was still open at the end of the data."
    good = t["net_pnl"] > 0 if len(trade) else None if today["order"] == ENTER or today["shares"] > 0 else move <= 0
    left, right = st.columns([1, 6], vertical_alignment="center")
    left.html(ui.vic_image({True: "happy", False: "sad", None: "thinking"}[good], 120))
    right.markdown(text)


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
        # Only today's decision sets this expression, so it gives nothing away about the future.
        mood = {BUY: "happy", SELL: "cautious"}.get(today["signal"], "thinking")
        st.html(ui.vic_image(mood, 150))
        ui.verdict(today, cfg)
        st.html(f'<p class="reason">{escape(explain(today, cfg))}</p>')

    st.subheader("Five opinions, one score", anchor=False)
    ui.balance(today, cfg)
    with st.expander("Check the arithmetic"):
        ui.table(_numbers(today, cfg))
        st.caption(f"Points are weight times (score - 50). Neutral 50 plus the points gives {today['conviction']:.1f}.")
    st.markdown(f"**What would have changed its mind?** {describe_flips(today, cfg)}")
    st.subheader("Position and risk", anchor=False)
    _risk_plan(today, cfg)
    _reveal(day, today, result)
