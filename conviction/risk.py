"""Risk rules: stop distance, position size, re-entry cooldown and the drawdown breaker."""

from __future__ import annotations

from dataclasses import dataclass
from math import floor

import pandas as pd

from .config import Risk


def average_true_range(bars: pd.DataFrame, lookback: int) -> pd.Series:
    previous = bars["close"].shift(1)
    true_range = pd.concat(
        [bars["high"] - bars["low"], (bars["high"] - previous).abs(), (bars["low"] - previous).abs()], axis=1
    ).max(axis=1, skipna=False)
    return true_range.rolling(lookback).mean()


@dataclass(frozen=True)
class Size:
    shares: int
    limited_by: str  # "risk budget", "position cap" or "cash"


def position_size(equity: float, cash: float, price: float, stop_distance: float, fee: float, risk: Risk) -> Size:
    """Largest whole number of shares allowed by all three limits. `fee` is a fraction of notional."""
    limits = {
        "risk budget": equity * risk.risk_per_trade / stop_distance,
        "position cap": equity * risk.max_position / price,
        "cash": cash / (price * (1 + fee)),
    }
    tightest = min(limits, key=limits.get)
    return Size(max(0, floor(limits[tightest])), tightest)


class RiskGate:
    """Tracks what currently forbids a new entry, and when the breaker must liquidate.

    Breaker: when closing equity is `max_drawdown` below its peak, sell at the next open and
    block entries for `breaker_pause_sessions`. Then trading resumes and the peak restarts from
    current equity. Waiting for equity to "recover" would deadlock: a flat account cannot recover.
    """

    def __init__(self, risk: Risk, equity: float) -> None:
        self.risk = risk
        self.peak = equity
        self.drawdown = 0.0
        self._paused_until: int | None = None
        self._cooldown_until = 0

    def on_stop(self, session: int) -> None:
        self._cooldown_until = session + self.risk.stop_cooldown_sessions

    def on_close(self, session: int, equity: float) -> bool:
        """Update with closing equity. Returns True on the session the breaker trips."""
        if self._paused_until is not None:
            if session < self._paused_until:
                self.drawdown = equity / self.peak - 1
                return False
            self._paused_until, self.peak = None, equity
        self.peak = max(self.peak, equity)
        self.drawdown = equity / self.peak - 1
        # Compared as prices, not ratios: 90 / 100 - 1 is slightly above -0.10 in floating point.
        if equity <= self.peak * (1 - self.risk.max_drawdown):
            self._paused_until = session + self.risk.breaker_pause_sessions
            return True
        return False

    def entry_block(self, session: int) -> str:
        """Why a new entry is forbidden at this close, or an empty string."""
        if self._paused_until is not None:
            return "drawdown breaker"
        if session < self._cooldown_until:
            return "stop cooldown"
        return ""
