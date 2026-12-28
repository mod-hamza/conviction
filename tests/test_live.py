"""The live page must use only real sessions, agree with the backtest, and survive a dead feed."""

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from conviction import data, live, seal
from conviction.config import load_config
from conviction.engine import run

NY = "America/New_York"


def at(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz=NY)


def with_new_days(closes: list[float], start: str = "2026-12-28") -> pd.DataFrame:
    """The sealed AAPL file followed by invented sessions."""
    old = data.load("AAPL")
    new = pd.DataFrame({"open": closes, "high": [c * 1.01 for c in closes], "low": [c * 0.99 for c in closes], "close": closes,
                        "volume": 4e7, "dividend": 0.0, "split": 0.0}, index=pd.bdate_range(start, periods=len(closes), name="date"))
    return pd.concat([old, new])


@pytest.mark.parametrize("now, rows, forming", [
    ("2026-12-28 08:00", 0, False),  # before the open: today's row is not a session yet
    ("2026-12-28 11:00", 1, True),
    ("2026-12-28 16:00", 1, False),
])
def test_only_real_sessions_count_and_an_open_day_is_marked(now, rows, forming):
    bars = with_new_days([350.0])
    kept, is_forming = live.trim(bars, at("2026-12-28 09:30"), at("2026-12-28 16:00"), at(now))
    assert len(kept) == len(bars) - 1 + rows and is_forming is forming


def test_a_missing_or_impossible_price_is_never_traded():
    bars = with_new_days([350.0, 351.0])
    bars.iloc[-1, bars.columns.get_loc("close")] = float("nan")
    hours = at("2026-12-29 09:30"), at("2026-12-29 16:00"), at("2026-12-29 11:00")
    kept, forming = live.trim(bars, *hours)
    assert len(kept) == len(bars) - 1 and not forming
    bars.iloc[-1, bars.columns.get_loc("close")] = -5.0
    with pytest.raises(ValueError):
        live.trim(bars, *hours)


def test_the_live_account_starts_in_cash_at_the_seal_with_the_same_score_as_the_backtest():
    cfg = load_config()
    daily = live.paper_account(with_new_days([350.0, 352.0, 349.0]), cfg).daily
    sealed = run(data.load("AAPL"), cfg).daily.iloc[-1]
    assert daily.index[0] == sealed.name and len(daily) == 4
    assert daily.iloc[0]["conviction"] == pytest.approx(sealed["conviction"])
    assert daily.iloc[0]["equity"] == cfg.starting_capital and daily.iloc[0]["shares"] == 0


def test_new_prices_never_change_an_earlier_decision():
    cfg = load_config()
    calm = live.paper_account(with_new_days([350.0, 352.0, 349.0]), cfg).daily
    crash = live.paper_account(with_new_days([350.0, 352.0, 150.0]), cfg).daily
    pd.testing.assert_frame_equal(calm.iloc[:-1], crash.iloc[:-1])


@pytest.fixture
def page(monkeypatch):
    """Opens the page on a given feed. None means the feed is down."""
    from app import live as view
    monkeypatch.setattr(seal, "is_official", lambda cfg: True)  # so a live settings change does not break these tests

    def open_page(feed):
        def fetch(symbol):
            if feed is None:
                raise ConnectionError("offline")
            return feed
        monkeypatch.setattr(live, "fetch", fetch)
        view._fetch.clear()
        return AppTest.from_string("from app import live\nlive.render()", default_timeout=60)
    yield open_page
    view._fetch.clear()


def feed(market_open: bool) -> live.Feed:
    minutes = pd.Series([350.0, 351.0], index=pd.date_range("2026-12-28 11:00", periods=2, freq="min", tz=NY))
    return live.Feed(with_new_days([351.0]), minutes, market_open, at("2026-12-28 11:02").tz_convert("UTC"))


@pytest.mark.parametrize("market_open", [True, False])
def test_page_renders_and_labels_an_unfinished_day(page, market_open):
    shown = page(feed(market_open)).run()
    assert not shown.exception, shown.exception
    assert any(s.value == "If the day closed now" for s in shown.subheader) is market_open


def test_page_says_so_when_the_feed_is_down_and_keeps_the_last_prices(page):
    shown = page(None).run()
    assert not shown.exception and "did not answer" in shown.warning[0].value and not shown.subheader
    shown = page(None)
    shown.session_state["live_feed_AAPL"] = feed(True)
    shown.run()
    assert not shown.exception and "Showing prices from 28 Dec, 21:32 IST" in shown.warning[0].value and shown.subheader


def test_page_refuses_to_run_changed_settings(page, monkeypatch):
    monkeypatch.setattr(seal, "is_official", lambda cfg: False)
    shown = page(feed(True)).run()
    assert not shown.exception and "frozen strategy" in shown.warning[0].value and not shown.subheader
