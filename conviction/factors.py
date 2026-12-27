"""The five factors, as raw measurements in units a person can read.

Every factor is signed so that 0 is neutral and positive favours owning the stock.
Every value on day t uses bars up to and including day t, never later ones.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

from .config import Config


def relative_volume(volume: pd.Series, window: int, cap: float) -> pd.Series:
    """Volume divided by the median of the *previous* `window` days, capped."""
    typical = volume.shift(1).rolling(window).median()
    return (volume / typical.where(typical > 0)).clip(upper=cap)


def wick_asymmetry(bars: pd.DataFrame) -> pd.Series:
    """(lower wick - upper wick) / range, in [-1, 1].

    +1: sellers drove price down and it all came back. -1: a rally that was fully sold.
    A day that closes where it traded in one direction scores near 0. Zero-range days score 0.
    """
    body_low = bars[["open", "close"]].min(axis=1)
    body_high = bars[["open", "close"]].max(axis=1)
    day_range = bars["high"] - bars["low"]
    lower, upper = body_low - bars["low"], bars["high"] - body_high
    return ((lower - upper) / day_range.where(day_range > 0)).clip(-1, 1).fillna(0.0)


def trend(bars: pd.DataFrame, cfg: Config) -> pd.Series:
    """ln(fast average / slow average)."""
    p = cfg.factors["trend"]
    close = bars["close"]
    return np.log(close.rolling(p["fast"]).mean() / close.rolling(p["slow"]).mean())


def momentum(bars: pd.DataFrame, cfg: Config) -> pd.Series:
    """Log price change over the lookback."""
    close = bars["close"]
    return np.log(close / close.shift(cfg.factors["momentum"]["lookback"]))


def volume_confirmation(bars: pd.DataFrame, cfg: Config) -> pd.Series:
    """ln(average relative volume on up days / same on down days).

    Averages, not sums: the number of up days is momentum's job, not this factor's.
    """
    lookback, norm = cfg.factors["volume"]["lookback"], cfg.normalization
    volume = relative_volume(bars["volume"], norm["relative_volume_window"], norm["relative_volume_cap"])
    change = bars["close"].diff()
    up = volume.where(change > 0).rolling(lookback, min_periods=1).mean()
    down = volume.where(change < 0).rolling(lookback, min_periods=1).mean()
    ratio = np.log(up.where(up > 0) / down.where(down > 0))
    # No up days or no down days in the window: nothing to compare, so neutral.
    warm = volume.rolling(lookback).count() == lookback
    return ratio.fillna(0.0).where(warm)


def volatility_regime(bars: pd.DataFrame, cfg: Config) -> pd.Series:
    """ln(long-run volatility / recent volatility): positive when the market is calmer than usual."""
    p = cfg.factors["volatility"]
    returns = np.log(bars["close"]).diff()
    fast, slow = returns.rolling(p["fast"]).std(), returns.rolling(p["slow"]).std()
    return np.log(slow.where(slow > 0) / fast.where(fast > 0))


def rejection_pressure(bars: pd.DataFrame, cfg: Config) -> pd.Series:
    """Our own factor: volume- and recency-weighted mean of wick asymmetry, in [-1, 1]."""
    p, norm = cfg.factors["rejection"], cfg.normalization
    volume = relative_volume(bars["volume"], norm["relative_volume_window"], norm["relative_volume_cap"])
    recency = 0.5 ** (np.arange(p["lookback"])[::-1] / p["half_life"])

    def weighted_sum(series: pd.Series) -> pd.Series:
        return series.rolling(p["lookback"]).apply(lambda window: window @ recency, raw=True)

    total = weighted_sum(volume)
    return weighted_sum(volume * wick_asymmetry(bars)) / total.where(total > 0)


@dataclass(frozen=True)
class Factor:
    label: str
    compute: Callable[[pd.DataFrame, Config], pd.Series]
    hypothesis: str
    formula: str  # {placeholders} are filled from the factor's settings
    reading: Callable[[float, dict], str]  # (raw value, settings) -> plain English


def _gap(raw: float) -> str:
    return f"{abs(np.expm1(raw)):.1%} {'above' if raw >= 0 else 'below'}"


FACTORS: dict[str, Factor] = {
    "trend": Factor(
        "Trend strength", trend,
        "Investors absorb news slowly, so a sustained direction tends to persist.",
        "ln(SMA{fast} / SMA{slow})",
        lambda x, p: f"the {p['fast']}-day average is {_gap(x)} the {p['slow']}-day average",
    ),
    "momentum": Factor(
        "Momentum", momentum,
        "Recent winners attract further buying over the following weeks.",
        "ln(close today / close {lookback} sessions ago)",
        lambda x, p: f"price is {_gap(x)} its level {p['lookback']} sessions ago",
    ),
    "volume": Factor(
        "Volume confirmation", volume_confirmation,
        "A move backed by heavy trading reflects broader conviction than one on thin volume.",
        "ln(mean relative volume on up days / on down days) over {lookback} sessions",
        lambda x, p: f"up days traded {np.exp(x):.2f}x the volume of down days over {p['lookback']} sessions",
    ),
    "volatility": Factor(
        "Volatility regime", volatility_regime,
        "Volatility clusters, and turbulent markets make both signals and stops less reliable.",
        "ln({slow}-day volatility / {fast}-day volatility)",
        lambda x, p: f"{p['fast']}-day volatility is {np.exp(-x):.2f}x its {p['slow']}-day level",
    ),
    "rejection": Factor(
        "Rejection Pressure", rejection_pressure,
        "Repeated recoveries from intraday selling, on real volume, hint at patient buyers underneath.",
        "volume- and recency-weighted mean of (lower wick - upper wick) / range, "
        "{lookback} sessions, half-life {half_life}",
        lambda x, p: f"wick balance is {x:+.2f} on a -1 to +1 scale: "
                     f"{'intraday dips are being bought' if x > 0 else 'intraday rallies are being sold'}",
    ),
}


def compute_raw(bars: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    return pd.DataFrame({name: factor.compute(bars, cfg) for name, factor in FACTORS.items()})
