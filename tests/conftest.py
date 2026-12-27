"""Synthetic market data, so tests never depend on the network or on AAPL's history."""

import numpy as np
import pandas as pd
import pytest

from conviction.config import load_config


def make_bars(rows, start="2017-01-02"):
    """rows: (open, high, low, close) or (open, high, low, close, dividend)."""
    index = pd.bdate_range(start, periods=len(rows), name="date")
    frame = pd.DataFrame([r[:4] for r in rows], columns=["open", "high", "low", "close"], index=index, dtype=float)
    return frame.assign(volume=1e6, dividend=[r[4] if len(r) > 4 else 0.0 for r in rows], split=0.0)


def make_table(bars, conviction, atr=1.0):
    return pd.DataFrame({"conviction": np.asarray(conviction, dtype=float), "atr": atr}, index=bars.index)


@pytest.fixture
def cfg():
    """Fixed settings: tests must not change when someone tunes strategy.yaml."""
    return load_config().override(**{
        "decision.entry_threshold": 60, "decision.exit_threshold": 50,
        "risk.risk_per_trade": 0.005, "risk.stop_atr_multiple": 2.0, "risk.max_position": 0.25,
        "risk.max_drawdown": 0.10, "risk.breaker_pause_sessions": 21, "risk.stop_cooldown_sessions": 5,
        "costs.commission_bps": 0, "costs.slippage_bps": 0, "costs.stop_slippage_bps": 0,
    })


@pytest.fixture(scope="session")
def market():
    """Seven years of random daily bars with realistic wicks and volume."""
    rng = np.random.default_rng(7)
    n = 1800
    close = 100 * np.exp(np.cumsum(rng.normal(0.0006, 0.015, n)))
    open_ = close * np.exp(rng.normal(0, 0.005, n))
    high = np.maximum(open_, close) * np.exp(np.abs(rng.normal(0, 0.006, n)))
    low = np.minimum(open_, close) * np.exp(-np.abs(rng.normal(0, 0.006, n)))
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close,
                         "volume": rng.lognormal(16, 0.4, n), "dividend": 0.0, "split": 0.0},
                        index=pd.bdate_range("2014-06-02", periods=n, name="date"))
