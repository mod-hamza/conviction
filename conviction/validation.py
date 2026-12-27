"""Data validation: refuse impossible bars, report unusual ones."""

from __future__ import annotations

import pandas as pd

PRICES = ["open", "high", "low", "close"]


def validate(bars: pd.DataFrame, reference_dates: pd.DatetimeIndex | None = None) -> dict[str, int]:
    """Raise ValueError on bars that cannot be traded; return counts of odd but usable ones.

    Nothing is filled in. A session missing from the source stays missing, so no trade or
    indicator value is ever built on an invented price.
    """
    if bars.empty:
        raise ValueError("no rows")
    if not bars.index.is_monotonic_increasing or bars.index.has_duplicates:
        raise ValueError("dates must be unique and ascending")
    if bars[PRICES + ["volume"]].isna().any().any():
        raise ValueError("missing price or volume values")
    if (bars[PRICES] <= 0).any().any() or (bars["volume"] < 0).any():
        raise ValueError("prices must be positive and volume must not be negative")
    # A cent-level tolerance absorbs split-adjustment rounding.
    tolerance = bars["close"] * 1e-4
    body_high, body_low = bars[["open", "close"]].max(axis=1), bars[["open", "close"]].min(axis=1)
    if ((bars["high"] + tolerance < body_high) | (bars["low"] - tolerance > body_low)).any():
        raise ValueError("open or close lies outside the high-low range")

    report = {
        "rows": len(bars),
        "zero_range_days": int((bars["high"] == bars["low"]).sum()),
        "zero_volume_days": int((bars["volume"] == 0).sum()),
        "moves_over_20pct": int((bars["close"].pct_change().abs() > 0.20).sum()),
        "calendar_gaps_over_4_days": int((bars.index.to_series().diff().dt.days > 4).sum()),
        "dividends": int((bars["dividend"] > 0).sum()),
        "splits": int((bars["split"] > 0).sum()),
    }
    if reference_dates is not None:
        window = reference_dates[(reference_dates >= bars.index[0]) & (reference_dates <= bars.index[-1])]
        report["sessions_missing_vs_peers"] = len(window.difference(bars.index))
    return report
