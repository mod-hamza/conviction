"""Data ingestion: download once, then always read the cached CSVs.

Yahoo's OHLC and volume are already adjusted for splits. They are NOT adjusted for dividends,
and we keep it that way: dividends are credited as cash, so there is one price series for
signals, fills and charts.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .validation import validate

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
COLUMNS = ["open", "high", "low", "close", "volume", "dividend", "split"]

# Fixed before any backtest was run: Dow 30 members in 2014, across sectors, winners and losers.
PEERS = ["INTC", "XOM", "KO", "WMT", "JPM", "BA", "PFE", "DIS"]
TBILL = "^IRX"  # 13-week US Treasury bill yield, percent per year
FETCH_START, FETCH_END = "2014-01-01", "2026-12-25"  # end is exclusive


def csv_path(symbol: str) -> Path:
    return DATA_DIR / f"{symbol.strip('^').lower()}_daily.csv"


def tidy(raw: pd.DataFrame) -> pd.DataFrame:
    """Yahoo's daily table with our column names and plain dates."""
    bars = raw.rename(columns=str.lower).rename(columns={"dividends": "dividend", "stock splits": "split"})
    bars = bars.reindex(columns=COLUMNS)
    bars.index = pd.DatetimeIndex(bars.index.tz_localize(None).normalize(), name="date")
    return bars.round(6)


def fetch(symbols: list[str]) -> None:
    """Download daily bars and record where they came from. Needs the network and yfinance."""
    import yfinance as yf

    DATA_DIR.mkdir(exist_ok=True)
    files = {}
    for symbol in symbols:
        raw = yf.Ticker(symbol).history(start=FETCH_START, end=FETCH_END, auto_adjust=False, actions=True)
        if raw.empty:
            raise RuntimeError(f"Yahoo returned no rows for {symbol}")
        bars = tidy(raw)
        path = csv_path(symbol)
        bars.to_csv(path, lineterminator="\n")
        files[path.name] = {
            "symbol": symbol,
            "rows": len(bars),
            "first": str(bars.index[0].date()),
            "last": str(bars.index[-1].date()),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    provenance = {
        "source": "Yahoo Finance via the yfinance package",
        "yfinance_version": yf.__version__,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "adjustment": "OHLC, volume and dividends are split-adjusted; prices are not dividend-adjusted",
        "files": files,
    }
    (DATA_DIR / "PROVENANCE.json").write_text(json.dumps(provenance, indent=2) + "\n")


def load(symbol: str, until: str | pd.Timestamp | None = None) -> pd.DataFrame:
    """Read and validate cached bars. `until` drops later rows, which is how the test period stays sealed."""
    path = csv_path(symbol)
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. Run: python -m conviction fetch")
    bars = pd.read_csv(path, index_col="date", parse_dates=["date"])
    if symbol != TBILL:  # a yield, not a tradeable price: it has no volume and can reach zero
        validate(bars)
    return bars if until is None else bars.loc[:pd.Timestamp(until)]
