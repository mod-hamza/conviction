"""Live experiment: the frozen strategy on new prices, as they arrive. Not part of the competition entry."""

from html import escape

import pandas as pd
import streamlit as st

from app import ui
from conviction import live, seal
from conviction.decision import ENTER, EXIT, explain

REFRESH = 30  # seconds
ZONE = "Asia/Kolkata"


@st.cache_data(ttl=REFRESH - 5, max_entries=len(live.SYMBOLS), show_spinner="Asking Yahoo for the latest prices")
def _fetch(symbol: str) -> live.Feed:
    """Shared by every viewer, so a room full of people still sends one request per refresh."""
    return live.fetch(symbol)


def _latest(symbol: str) -> live.Feed:
    """The newest prices, or the last ones this viewer received when the feed does not answer."""
    key = f"live_feed_{symbol}"
    try:
        st.session_state[key] = _fetch(symbol)
    except Exception as error:  # the feed is outside our control: any failure must leave the page standing
        kept = st.session_state.get(key)
        since = f" Showing prices from {kept.fetched_at.tz_convert(ZONE):%d %b, %H:%M} IST." if kept else ""
        st.warning(f"The price feed did not answer ({type(error).__name__}).{since} Trying again every {REFRESH} seconds. "
                   "Every other page works without it.", icon=":material/cloud_off:")
        if not kept:
            st.stop()
    return st.session_state[key]


def _next_step(day: pd.Series, forming: bool) -> tuple[str, str, str]:
    when = "if the day closed now" if forming else "at the next open"
    if day["order"] == ENTER:
        return "Next order", f"Buy {day['planned_shares']:,.0f}", when
    if day["order"] == EXIT:
        return "Next order", "Sell all", when
    return "Next order", "None", f"blocked by {day['blocked_by']}" if day["blocked_by"] else when


def _prices(feed: live.Feed) -> None:
    minutes = feed.minutes
    if minutes.empty:
        st.info("No minute prices for this day.")
        return
    times = minutes.index.tz_convert(ZONE).tz_localize(None)  # plotly would otherwise redraw them in UTC
    st.subheader("Latest session, minute by minute", anchor=False)
    fig = ui.figure(330, showlegend=False)
    fig.add_scatter(x=times, y=minutes, mode="lines", line=dict(color=ui.FOR, width=2), hovertemplate="$%{y:,.2f}")
    fig.add_scatter(x=times[-1:], y=minutes.iloc[-1:], mode="markers", marker=dict(size=10, color=ui.TEXT), hoverinfo="skip")
    fig.update_yaxes(tickprefix="$")
    ui.show(fig, "live_minutes")
    st.caption("India time. Includes trading before and after regular hours, which the strategy ignores.")


@st.fragment(run_every=REFRESH)
def _panel(symbol: str, cfg) -> None:
    feed = _latest(symbol)
    daily = live.paper_account(feed.bars, cfg).daily
    day, start, forming = daily.iloc[-1], daily.index[0], feed.market_open
    price, seen = ((feed.minutes.iloc[-1], f"{feed.minutes.index[-1].tz_convert(ZONE):%d %b, %H:%M} IST")
                   if len(feed.minutes) else (day["close"], f"close of {day.name:%d %b}"))
    st.html(f'<div class="status" style="margin-top:0"><span class="dot" style="background:{ui.FOR if forming else ui.QUIET}">'
            f'</span><b>{"Market open" if forming else "Market closed"}.</b> Checked '
            f'{feed.fetched_at.tz_convert(ZONE):%H:%M:%S} IST, again every {REFRESH} seconds.</div>')
    ui.tiles([
        ("Last price", f"${price:,.2f}", seen),
        ("Paper account", f"${day['equity']:,.0f}", f"{day['equity'] / cfg.starting_capital - 1:+.2%} since {start:%d %b %Y}"),
        ("Position", f"{day['shares']:,.0f} shares" if day["shares"] else "All cash", f"{day['exposure']:.1%} of the account"),
        _next_step(day, forming),
        ("New sessions finished", f"{len(daily) - 1 - forming}", f"after {start:%d %B}"),
    ])
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        st.subheader("If the day closed now" if forming else f"Decision at the {day.name:%d %B} close", anchor=False)
        ui.verdict(day, cfg)
        st.html(f'<p class="reason">{escape(explain(day, cfg))}</p>')
        if forming:
            st.caption("Not final. The score moves with the price, and today's volume is still incomplete. Only the closing score can "
                       "place an order.")
    with right:
        _prices(feed)
    st.subheader("Five opinions, one score", anchor=False)
    ui.balance(day, cfg)

    st.subheader(f"Every decision since {start:%d %B}", anchor=False)
    log = daily.iloc[::-1]
    names = [f"{d:%d %b %Y}" for d in log.index]
    if forming:
        names[0] += " (so far)"
    ui.table(pd.DataFrame({
        "Close": log["close"].map("${:,.2f}".format), "Score": log["conviction"].map("{:.1f}".format), "Signal": log["signal"],
        "Order for next open": log["order"].map({ENTER: "Buy", EXIT: "Sell"}).fillna("-"), "What happened": log["event"].replace("", "-"),
        "Account": log["equity"].map("${:,.2f}".format)}).set_axis(names))
    st.caption(f"The account starts in cash at the {start:%d %B} close, so its first order can only fill on a price that came later. "
               "It is recalculated from Yahoo's prices each time, so a later correction by Yahoo would show up here.")


def render() -> None:
    cfg = ui.settings()
    ui.header("Live experiment", "The frozen strategy on new prices, with a simulated account and no broker.")
    st.info("This page is separate from the competition entry, which uses historical AAPL data only. A few days of paper trading say "
            "nothing about performance.", icon=":material/science:")
    if not seal.is_official(cfg):
        st.warning("The live test runs only with the frozen strategy. Restore the original settings, code and data to see it.",
                   icon=":material/lock:")
        return
    symbol = st.segmented_control("Market", live.SYMBOLS, default=live.SYMBOLS[0], key="live_symbol", required=True,
                                  label_visibility="collapsed")
    if symbol == live.ROUND_THE_CLOCK:
        st.caption("Ethereum trades day and night, so you can watch the system react while New York is closed. The strategy was built for "
                   "stocks. This is a demonstration, not evidence.")
    elif symbol != cfg.symbol:
        st.caption(f"The strategy was designed on {cfg.symbol}. Other stocks are here to try the same rules.")
    _panel(symbol, cfg)
