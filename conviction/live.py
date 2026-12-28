"""Live paper test: the frozen strategy on prices that arrive after the project was sealed.

Simulated money only. Nothing here writes a file or touches the frozen data, so live prices can
never change the strategy or the published results.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .config import Config
from .data import FETCH_START, PEERS, tidy
from .engine import Result, score_bars, simulate
from .validation import PRICES, validate

ROUND_THE_CLOCK = "ETH-USD"  # trades day and night, so the feed can be seen moving while New York is closed
SYMBOLS = ["AAPL", *PEERS, ROUND_THE_CLOCK]


@dataclass(frozen=True)
class Feed:
    bars: pd.DataFrame  # daily bars; the last one is still forming while the market is open
    minutes: pd.Series  # prices through the latest day, including pre-market and after hours
    market_open: bool
    fetched_at: pd.Timestamp


def trim(bars: pd.DataFrame, opens: pd.Timestamp, closes: pd.Timestamp, now: pd.Timestamp) -> tuple[pd.DataFrame, bool]:
    """Drop bars that are not real sessions yet, and say whether the last one is still forming."""
    bars = bars.dropna(subset=PRICES + ["volume"])
    today = opens.tz_localize(None).normalize()
    if now < opens:
        bars = bars.loc[bars.index < today]
    validate(bars)
    return bars, bool(opens <= now < closes and bars.index[-1] == today)


def fetch(symbol: str) -> Feed:
    """Ask Yahoo for the full daily history and the latest day's minute prices. Raises when it does not answer."""
    import yfinance as yf

    ticker = yf.Ticker(symbol)
    raw = ticker.history(start=FETCH_START, auto_adjust=False, actions=True)
    if raw.empty:
        raise RuntimeError(f"Yahoo returned no rows for {symbol}")
    hours = ticker.history_metadata["currentTradingPeriod"]["regular"]
    now = pd.Timestamp.now("UTC")
    bars, market_open = trim(tidy(raw), hours["start"], hours["end"], now)
    minutes = ticker.history(period="1d", interval="1m", prepost=True)
    return Feed(bars, minutes["Close"].dropna() if len(minutes) else pd.Series(dtype=float), market_open, now)


def paper_account(bars: pd.DataFrame, cfg: Config) -> Result:
    """Start in cash at the last sealed close. Its order is the first one that fills on unseen prices."""
    start = bars.index[bars.index <= cfg.periods["test"][1]][-1]
    return simulate(bars.loc[start:], score_bars(bars, cfg).loc[start:], cfg)
